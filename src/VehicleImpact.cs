using System;
using System.Collections.Generic;
using DirtBike.Sim;
using ProtoBuf;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.GameContent;

namespace DirtBike
{
    /// <summary>Server -> driver: your vehicle ran into an animal and loses this much speed (blocks/s).</summary>
    [ProtoContract]
    public class AnimalHitMsg
    {
        [ProtoMember(1)] public long VehicleId;
        [ProtoMember(2)] public float Loss;
    }

    /// <summary>
    /// Server: what a driven vehicle, and what it tows, does to the animals in its way (the physics are in <see cref="Impact"/>). It looks at
    /// the ground covered between two positions of the vehicle. The first touch is the hit: damage by masses and speed, with the driver as the
    /// cause so that herds, drops and statistics work as with a weapon, and a push. As long as the two still touch, the animal is only
    /// shoved along; it can be hit again after a second without contact. What cannot get out of the way of a really heavy machine is crushed.
    /// Positions and speed come from the driver's client, so the speed is capped by the distance covered and by what the vehicle can do.
    /// </summary>
    public sealed class VehicleImpact
    {
        const double Forget = 1.0, MaxSegment = 12, Heavy = 1500;

        struct Contact
        {
            public long Id;
            /// <summary>Last touch, last loss of speed reported and the hit itself, seconds of <see cref="clock"/>.</summary>
            public double Touched, Told, Struck;
            /// <summary>Seconds it has been pushed without moving; where it stood then.</summary>
            public double Stuck, X, Z;
            /// <summary>Speed it is pushed along with (blocks/s).</summary>
            public double PushX, PushZ;
        }

        /// <summary>A vehicle or trailer on its way: where it was last seen.</summary>
        struct Track { public long Id; public double X, Z; public bool Have; }

        readonly Contact[] contacts = new Contact[16];
        readonly List<Entity> near = new List<Entity>();
        readonly ActionConsumable<Entity> collect;
        readonly Vec3d centre = new Vec3d();
        EntityPartitioning partitions;
        Track front, behind;
        double clock, acc, loss;
        long self, towed;

        public VehicleImpact()
        {
            collect = e => { if (IsTarget(e)) near.Add(e); return true; };
        }

        /// <summary>Another driver, or none: forget where it was.</summary>
        public void Reset()
        {
            front.Have = behind.Have = false; acc = 0;
            Array.Clear(contacts, 0, contacts.Length);
        }

        /// <summary>Once per server tick while a player drives it. Returns the speed the vehicle loses (0 = nothing in the way).</summary>
        public float Update(ICoreServerAPI sapi, EntityDirtBike vehicle, IServerPlayer driver, DirtBikeConfig cfg, SimTuning tuning, float dt)
        {
            if (cfg == null || !cfg.HitAnimals || tuning == null || driver?.Entity == null) { front.Have = behind.Have = false; return 0; }
            clock += dt; acc += dt;
            Push(sapi);
            EntityPos p = vehicle.Pos;
            self = vehicle.EntityId;
            EntityTrailer trailer = vehicle.Towed;
            towed = trailer?.EntityId ?? 0;
            if (behind.Id != towed) { behind.Id = towed; behind.Have = false; }
            double dx = p.X - front.X, dz = p.Z - front.Z, d = Math.Sqrt(dx * dx + dz * dz);
            if (!front.Have || d > MaxSegment || acc > 1)
            {
                // standing, a gap in the updates or a teleport: nothing was run over on the way
                front.X = p.X; front.Z = p.Z; front.Have = true; acc = 0; behind.Have = false;
                return 0;
            }
            if (d < 1e-3) return 0;   // no news from the driver (about 15 a second)
            // as in ObstacleBreaker: the packets come in bursts, so the client's own speed counts and the distance only caps it
            double byDist = d / Math.Max(1.0 / 15, acc), mx = p.Motion.X * 60, mz = p.Motion.Z * 60, byMotion = Math.Sqrt(mx * mx + mz * mz);
            double speed = Math.Min(byMotion > 0.01 ? Math.Min(byMotion, byDist) : byDist, 1.15 * Math.Max(tuning.MaxSpeed, tuning.BoostMaxSpeed));
            front.X = p.X; front.Z = p.Z;
            double span = acc;
            acc = 0; loss = 0;
            if (!(speed > 0.3)) { behind.Have = false; return 0; }

            double mass = vehicle.Profile.Mass + (trailer?.Profile.Mass ?? 0);
            VehicleProfile v = vehicle.Profile;
            double half = Math.Max(0.35, tuning.FootprintHalfWidth), nose = tuning.NoseOffset, tail = tuning.TailOffset;
            Find(sapi, p, Math.Max(nose, -tail) + d + 5);
            if (near.Count > 0)
            {
                if (v.Dozer != null) Sweep(sapi, vehicle, driver, cfg, p, dx, dz, d, speed, span, mass, v.Dozer.BladeAhead - 0.4, v.Dozer.BladeAhead + 0.5, 0, 2.1, 1.6);
                Sweep(sapi, vehicle, driver, cfg, p, dx, dz, d, speed, span, mass, tail, nose, 0, half, half > 0.56 ? 1.6 : 1.2);
            }
            if (trailer != null && trailer.Alive && trailer.Pos.Dimension == p.Dimension)
            {
                EntityPos t = trailer.Pos;
                double tx = t.X - behind.X, tz = t.Z - behind.Z, td = Math.Sqrt(tx * tx + tz * tz);
                if (behind.Have && td > 1e-3 && td < MaxSegment)
                {
                    TrailerSpec s = trailer.Spec;
                    ImplementSpec im = trailer.Profile.Implement;
                    Find(sapi, t, s.Length + td + 5);
                    if (near.Count > 0)
                    {
                        Sweep(sapi, trailer, driver, cfg, t, tx, tz, td, speed, span, mass, -s.Tail, 0.6 * s.Length, 0, s.HalfWidth, 1.4);
                        // a harvester works beside the track of the tractor
                        if (im != null && im.Side != 0) Sweep(sapi, trailer, driver, cfg, t, tx, tz, td, speed, span, mass, im.At - 0.8, im.At + 0.8, im.Side, 0.5 * im.Width, 1.4);
                    }
                }
                behind.X = t.X; behind.Z = t.Z; behind.Have = true;
            }
            near.Clear();
            return (float)Math.Min(loss, 0.95 * speed);
        }

        // ================================================================== who

        void Find(ICoreServerAPI sapi, EntityPos p, double radius)
        {
            near.Clear();
            centre.Set(p.X, p.InternalY, p.Z);
            partitions ??= sapi.ModLoader.GetModSystem<EntityPartitioning>();
            // the partitions end at the height of the ordinary world
            if (partitions != null && p.Dimension == 0) partitions.WalkEntities(centre.X, centre.Y, centre.Z, radius, collect, null, EnumEntitySearchType.Creatures);
            else foreach (Entity e in sapi.World.GetEntitiesAround(centre, (float)radius, 6)) collect(e);
        }

        /// <summary>Animals and monsters. No players or anybody who looks like one, no stands, boats or vehicles, nothing that carries or rides.</summary>
        bool IsTarget(Entity e)
        {
            if (e == null || !e.Alive || e.EntityId == self || e.EntityId == towed || e is not EntityAgent a) return false;
            if (e is EntityHumanoid && e is not EntityDrifter) return false;   // players, traders, villagers, straw dummies, other mods' people
            if (e is EntityArmorStand || e is EntityAnimalBot || e is EntityMechHelper || e is EntityFish) return false;
            if (a.MountedOn != null || e.State == EnumEntityState.Despawned || e.CollisionBox == null || e.CollisionBox.Y2 < 0.15f) return false;
            IMountable mount = e.GetInterface<IMountable>();
            return mount == null || !mount.AnyMounted();
        }

        // ================================================================== the hit

        /// <summary>
        /// One box of a vehicle along the way it just made: <paramref name="back"/>..<paramref name="lead"/> ahead of its origin, its middle
        /// <paramref name="side"/> to the left, reaching <paramref name="half"/> to both sides.
        /// </summary>
        void Sweep(ICoreServerAPI sapi, Entity body, IServerPlayer driver, DirtBikeConfig cfg, EntityPos p, double dx, double dz, double d, double speed, double span,
            double mass, double back, double lead, double side, double half, double height)
        {
            double sin = Math.Sin(p.Yaw), cos = Math.Cos(p.Yaw), wx = dx / d, wz = dz / d;
            bool forward = dx * sin + dz * cos >= 0;
            for (int i = 0; i < near.Count; i++)
            {
                Entity e = near[i];
                EntityPos q = e.Pos;
                if (!e.Alive || q.Dimension != p.Dimension || q.Y > p.Y + height || q.Y + e.CollisionBox.Y2 < p.Y + 0.1) continue;
                double rx = q.X - p.X, rz = q.Z - p.Z, r = 0.5 * Math.Max(e.CollisionBox.XSize, e.CollisionBox.ZSize);
                double ahead = rx * sin + rz * cos, left = rx * cos - rz * sin - side;
                if (Math.Abs(left) > half + r || ahead > lead + r + (forward ? 0 : d) || ahead < back - r - (forward ? d : 0)) continue;

                double animal = Impact.AnimalMass(e.Code?.Domain == "game" ? e.Code.Path : null, e.CollisionBox.XSize, e.CollisionBox.Y2);
                int c = Slot(e.EntityId, out bool fresh);
                ref Contact at = ref contacts[c];
                if (!fresh && at.Touched == clock) continue;   // the blade or the vehicle in front has it already
                // its own way counts: what runs from the vehicle is hit less hard (Motion is a guess for animals, so not more than a sprint)
                double own = GameMath.Clamp((q.Motion.X * wx + q.Motion.Z * wz) * 60, -8, 8), closing = Math.Max(0, speed - own);
                double hit = closing * Impact.Square(left, half, r), gain = Impact.AnimalGain(hit, mass, animal);
                // which way it goes: along, and out of the way of the middle
                double away = GameMath.Clamp(left / Math.Max(0.3, half), -1, 1);
                if (Math.Abs(away) < 0.15) away = (e.EntityId & 1) == 0 ? 0.15 : -0.15;
                double ax = cos * away, az = -sin * away;
                if (fresh)
                {
                    at.Stuck = 0; at.X = q.X; at.Z = q.Z; at.Told = clock;
                    // it walked into the side of the vehicle: no hit, just no way through
                    bool ran = forward ? ahead < lead - d - r - 0.5 : ahead > back + d + r + 0.5;
                    if (!ran)
                    {
                        at.Struck = clock;
                        loss += Impact.VehicleLoss(hit, mass, animal);
                        Strike(sapi, body, driver, cfg, e, hit, gain, animal, wx + 0.35 * ax, wz + 0.35 * az);
                    }
                }
                else if (e.Alive)
                {
                    double moved = Math.Abs(q.X - at.X) + Math.Abs(q.Z - at.Z);
                    at.Stuck = moved < 0.3 * d && Math.Abs(left) < 0.8 * half ? at.Stuck + span : 0;
                    at.X = q.X; at.Z = q.Z;
                    if (mass >= Heavy && at.Stuck > 0.7)
                    {
                        at.Stuck = 0;
                        Damage(body, driver, cfg, e, 0.25 * Math.Min(2, mass / (10 * animal)), 0);
                    }
                    // a bear in front of a bike goes on holding it back
                    if (clock - at.Told > 0.25 && closing > 1) { at.Told = clock; loss += 0.6 * Impact.VehicleLoss(hit, mass, animal); }
                }
                at.Touched = clock;
                double share = mass / (mass + animal);
                at.PushX = speed * share * wx + 2.5 * share * ax;
                at.PushZ = speed * share * wz + 2.5 * share * az;
                if (!e.Alive || animal > 1500) at.PushX = at.PushZ = 0;
            }
        }

        void Strike(ICoreServerAPI sapi, Entity body, IServerPlayer driver, DirtBikeConfig cfg, Entity e, double hit, double gain, double animal, double dirX, double dirZ)
        {
            if (gain < 1.5) return;
            Damage(body, driver, cfg, e, Impact.Hurt(gain, animal), gain);
            float volume = (float)GameMath.Clamp(0.15 + hit / 25, 0.15, 1) * (float)GameMath.Clamp(0.45 + animal / 150, 0.45, 1);
            sapi.World.PlaySoundAt(Thud, e.Pos.X, e.Pos.InternalY + 0.3, e.Pos.Z, null, true, 32, volume);
            if (animal > 1500) return;   // bosses stand like a wall
            // thrown: in the air it keeps its speed, on the ground the game brakes it within half a block
            double n = Math.Max(1e-6, Math.Sqrt(dirX * dirX + dirZ * dirZ)), v = Math.Min(13, 0.85 * gain) / 60;
            Vec3d m = e.Pos.Motion;
            m.X = v * dirX / n; m.Z = v * dirZ / n;
            if (gain > 3) m.Y = Math.Max(m.Y, Math.Min(4.5, 0.3 * gain) / 60);
        }

        static readonly AssetLocation Thud = new AssetLocation("game:sounds/thud");

        /// <summary>Takes this share of its full health; the driver is the cause (the game itself asks for the driver's right to attack creatures).</summary>
        static void Damage(Entity body, IServerPlayer driver, DirtBikeConfig cfg, Entity e, double share, double gain)
        {
            double scale = cfg.HitAnimalsDamage;
            if (!(share > 0) || !(scale > 0)) return;
            var health = e.GetBehavior<EntityBehaviorHealth>();
            if (health == null) return;
            double damage = Math.Min(200, Math.Min(share, 3) * health.MaxHealth * Math.Min(scale, 100));
            e.ReceiveDamage(new DamageSource
            {
                Source = EnumDamageSource.Entity, Type = EnumDamageType.BluntAttack, SourceEntity = body, CauseEntity = driver.Entity,
                DamageTier = 3, KnockbackStrength = 0, IgnoreInvFrames = true,
            }, (float)damage);
        }

        /// <summary>Every tick: takes what is touched along, against the brakes the game puts on everything that stands on the ground.</summary>
        void Push(ICoreServerAPI sapi)
        {
            for (int i = 0; i < contacts.Length; i++)
            {
                ref Contact c = ref contacts[i];
                if (c.Id == 0 || clock - c.Touched > 0.12 || clock - c.Struck < 0.2 || (c.PushX == 0 && c.PushZ == 0)) continue;
                Entity e = sapi.World.GetEntityById(c.Id);
                if (e == null || !e.Alive || !e.OnGround) continue;   // in the air it flies on
                double x = 1.7 * c.PushX / 60, z = 1.7 * c.PushZ / 60, n = Math.Sqrt(x * x + z * z);
                if (n > 0.35) { x *= 0.35 / n; z *= 0.35 / n; n = 0.35; }
                Vec3d m = e.Pos.Motion;
                double along = (m.X * x + m.Z * z) / Math.Max(1e-9, n);
                if (along >= n) continue;
                m.X = x; m.Z = z;
            }
        }

        /// <summary>The contact with this animal; fresh when they did not touch in the last second. The oldest one makes room.</summary>
        int Slot(long id, out bool fresh)
        {
            int free = 0;
            for (int i = 0; i < contacts.Length; i++)
            {
                if (contacts[i].Id == id) { fresh = clock - contacts[i].Touched > Forget; return i; }
                if (contacts[i].Id == 0 ? contacts[free].Id != 0 : contacts[free].Id != 0 && contacts[i].Touched < contacts[free].Touched) free = i;
            }
            contacts[free] = new Contact { Id = id, Struck = -1 };
            fresh = true;
            return free;
        }
    }
}
