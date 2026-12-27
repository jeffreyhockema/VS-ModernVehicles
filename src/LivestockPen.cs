using System;
using System.Collections.Generic;
using System.Linq;
using System.Runtime.CompilerServices;
using System.Text;
using DirtBike.Sim;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Config;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.API.Util;
using Vintagestory.GameContent;

namespace DirtBike
{
    /// <summary>The pen of a livestock trailer. Points and the box in model pixels, kept as blocks: forward, up, left.</summary>
    public sealed class PenSpec
    {
        public float Floor, Fwd0, Fwd1, Up0, Up1, Left0, Left1;
        /// <summary>Length of the ramp when it lies on the ground.</summary>
        public float Ramp = 1.5f;
        /// <summary>Four places for small animals (front left and right, rear left and right) and two for large ones side by side, each as long as the pen.</summary>
        public Vec2f[] Small, Large;

        public static PenSpec Read(JsonObject c)
        {
            if (c == null || !c.Exists) return null;
            JsonObject b = c["box"];
            var s = new PenSpec { Floor = c["floor"].AsFloat(9) / 16f, Ramp = c["ramp"].AsFloat(24) / 16f };
            float x1 = b["x1"].AsFloat(), x2 = b["x2"].AsFloat(), z1 = b["z1"].AsFloat(), z2 = b["z2"].AsFloat();
            s.Fwd0 = (8 - Math.Max(x1, x2)) / 16f; s.Fwd1 = (8 - Math.Min(x1, x2)) / 16f;
            s.Up0 = b["y1"].AsFloat() / 16f; s.Up1 = b["y2"].AsFloat() / 16f;
            s.Left0 = (Math.Min(z1, z2) - 8) / 16f; s.Left1 = (Math.Max(z1, z2) - 8) / 16f;
            Vec2f[] Places(JsonObject list) => (list.AsArray() ?? Array.Empty<JsonObject>()).Select(p => new Vec2f((8 - p["x"].AsFloat(8)) / 16f, (p["z"].AsFloat(8) - 8) / 16f)).ToArray();
            s.Small = Places(c["small"]); s.Large = Places(c["large"]);
            return s.Small.Length == 2 * s.Large.Length ? s : null;
        }
    }

    /// <summary>
    /// The animals on a livestock trailer. They stay the animals they are, sitting on places as a player sits on a seat, so everything the game
    /// does with them goes on (they grow, get hungry, give milk); only their will to walk is taken away meanwhile.
    ///
    /// The trailer keeps which animal stands where (<see cref="HerdKey"/>, one entity id per place, negative while it walks out) and whether
    /// the gate is down. The server decides who boards; every side lets the animal walk up and down the ramp by itself from there.
    /// </summary>
    public sealed class LivestockPen
    {
        public const string GateKey = "morvGate", HerdKey = "morvHerd";
        /// <summary>How far a player may be from an animal that follows a rope or feed in their hand (blocks).</summary>
        const double Near = 8;

        public readonly EntityTrailer Trailer;
        public readonly PenSpec Spec;
        /// <summary>The small ones first, then the large ones.</summary>
        public readonly PenPlace[] Places;
        float look;
        readonly Dictionary<long, long> out_ = new Dictionary<long, long>(), told = new Dictionary<long, long>();
        readonly int[] missing;

        public LivestockPen(EntityTrailer trailer, PenSpec spec)
        {
            Trailer = trailer; Spec = spec;
            Places = spec.Small.Concat(spec.Large).Select((p, i) => new PenPlace(this, i, p.X, p.Y)).ToArray();
            missing = new int[Places.Length];
        }

        bool Server => Trailer.World.Side == EnumAppSide.Server;
        public bool GateOpen => Trailer.WatchedAttributes.GetBool(GateKey);

        long[] Herd
        {
            get
            {
                long[] h = (Trailer.WatchedAttributes[HerdKey] as LongArrayAttribute)?.value;
                return h != null && h.Length == Places.Length ? h : new long[Places.Length];
            }
        }

        void Write(int place, long id)
        {
            long[] h = (long[])Herd.Clone();
            if (h[place] == id) return;
            h[place] = id;
            Trailer.WatchedAttributes[HerdKey] = new LongArrayAttribute(h);
            Trailer.WatchedAttributes.MarkPathDirty(HerdKey);
            Trailer.MarkModified();
        }

        public bool Empty => Herd.All(id => id == 0);

        /// <summary>Is there an animal that could walk out (and is not on its way already)?</summary>
        public bool AnyWaiting => Herd.Any(id => id > 0);

        /// <summary>The two places share the room.</summary>
        bool Overlap(int a, int b)
        {
            int n = Spec.Small.Length;
            if (a == b) return true;
            if (a >= n && b >= n) return false;
            if (a < n && b < n) return false;
            return Math.Abs(Places[a].Left - Places[b].Left) < 0.4f;   // a large one takes its whole side
        }

        /// <summary>1 = small, 2 = large, 0 = too big for the trailer. A sheep is small, an elk large.</summary>
        static int Size(Entity e)
        {
            Cuboidf b = e.CollisionBox;
            float wide = Math.Max(b.X2 - b.X1, b.Z2 - b.Z1), high = b.Y2;
            return wide > 1.7f || high > 2.2f ? 0 : wide * high > 1.9f ? 2 : 1;
        }

        int FreeFor(int size)
        {
            long[] h = Herd;
            int n = Spec.Small.Length, from = size == 2 ? n : 0, to = size == 2 ? Places.Length : n;
            // small ones fill one side after the other, so that a large one still fits beside two of them
            foreach (int i in Enumerable.Range(from, to - from).OrderBy(i => Places[i].Left))
            {
                bool free = true;
                for (int k = 0; k < h.Length && free; k++) free = h[k] == 0 || !Overlap(i, k);
                if (free) return i;
            }
            return -1;
        }

        // ================================================================== server

        /// <summary>Server, every tick of the trailer.</summary>
        public void ServerTick(float dt)
        {
            bool open = GateOpen;
            if (open && Trailer.Rolling) { SetGate(false); open = false; }
            for (int i = 0; i < Places.Length; i++)
                if (Places[i].Passenger is EntityAgent a && Places[i].WalkedOut) { LetGo(i, a); }
            if ((look += dt) < 0.4f) return;
            look = 0;
            Check();
            if (open) Board();
        }

        void SetGate(bool open)
        {
            Trailer.WatchedAttributes.SetBool(GateKey, open);
            Trailer.MarkModified();
            Trailer.World.PlaySoundAt(new AssetLocation(open ? "game:sounds/block/door" : "game:sounds/effect/latch"), Trailer, null, true, 16, 0.8f);
            if (open) return;
            // whoever was on the way out turns round
            long[] h = Herd;
            for (int i = 0; i < h.Length; i++) if (h[i] < 0) { Write(i, -h[i]); Places[i].Turn(false); }
        }

        /// <summary>Do the animals of the list still stand in their places?</summary>
        void Check()
        {
            long[] h = Herd;
            for (int i = 0; i < h.Length; i++)
            {
                long id = Math.Abs(h[i]);
                Entity on = Places[i].Passenger;
                if (id == 0) { missing[i] = 0; if (on is EntityAgent stray) stray.TryUnmount(); continue; }
                Entity e = Trailer.World.GetEntityById(id);
                if (e is EntityAgent a && a.State != EnumEntityState.Despawned)
                {
                    missing[i] = 0;
                    if (!a.Alive) { LetGo(i, a); continue; }
                    // came back from the save before the trailer did
                    if (on == null) Seat(a, i);
                    continue;
                }
                // gone: grown up into another one, taken away, or its part of the land is not loaded yet
                if (Grown(i) is EntityAgent now) { Write(i, now.EntityId); Seat(now, i); continue; }
                if (++missing[i] > 75) { missing[i] = 0; Write(i, 0); }
            }
        }

        /// <summary>A young animal that grows up is replaced by a new one in the same place.</summary>
        EntityAgent Grown(int place)
        {
            if (missing[place] > 8) return null;
            EntityPos at = Places[place].SeatPosition;
            return Trailer.World.GetNearestEntity(at.XYZ, 1.2f, 2, e => e is EntityAgent a && a.Alive && a.MountedOn == null && Suits(a) && Size(a) != 0) as EntityAgent;
        }

        static bool Suits(Entity e) => e is EntityAgent a && e.Alive && e is not EntityHumanoid && a.MountedOn == null && e.HasBehavior<EntityBehaviorTaskAI>() && e.CollisionBox != null
            && (e.GetInterface<IMountable>() is not IMountable m || !m.AnyMounted());

        void Seat(EntityAgent a, int place)
        {
            Calm(a);
            a.TryMount(Places[place]);
        }

        /// <summary>Whoever is led or lured to the ramp walks in.</summary>
        void Board()
        {
            BikePose pose = Trailer.FreshPose();
            float foot = Spec.Fwd0 - Spec.Ramp;
            pose.BodyPoint(-foot, 0, 0, out double fx, out double fy, out double fz);
            var at = new Vec3d(fx, fy + Trailer.Pos.InternalY - Trailer.Pos.Y, fz);
            long now = Trailer.World.ElapsedMilliseconds;
            if (out_.Count > 0) foreach (long id in out_.Where(o => o.Value < now).Select(o => o.Key).ToList()) out_.Remove(id);
            Entity[] around = Trailer.World.GetEntitiesAround(at, 9, 4, Suits);
            if (around.Length == 0) return;
            IPlayer[] players = Trailer.World.GetPlayersAround(at, 10, 6);
            if (players == null || players.Length == 0) return;
            foreach (Entity e in around)
            {
                var a = (EntityAgent)e;
                if (out_.ContainsKey(a.EntityId)) continue;
                EntityPlayer who = Leader(a, out bool roped) ?? Feeder(a, players);
                if (who == null) continue;
                double dx = a.Pos.X - pose.X, dz = a.Pos.Z - pose.Z, s = Math.Sin(pose.Yaw), c = Math.Cos(pose.Yaw), f = dx * s + dz * c, l = dx * c - dz * s;
                double slack = roped ? 2.6 : 1.4;
                bool there = f > foot - slack && f < Spec.Fwd0 + 0.8 && Math.Abs(l) < Spec.Left1 + slack - 0.6 && Math.Abs(a.Pos.Y - pose.BaseY) < 1.6;
                if (!there)
                {
                    // the one that follows a rope is on its way; feed has to be followed up to the ramp
                    if (!roped) a.GetBehavior<EntityBehaviorTaskAI>()?.PathTraverser?.WalkTowards(new Vec3d(fx, a.Pos.Y, fz), 0.012f, 0.6f, () => { }, () => { });
                    continue;
                }
                if (who.Player is IPlayer p && !VehicleAccess.Allowed(Trailer, p, EnumBlockAccessFlags.Use, tell: false)) continue;
                int size = Size(a), place = size == 0 ? -1 : FreeFor(size);
                if (place < 0)
                {
                    if (told.TryGetValue(who.EntityId, out long until) && until > now) continue;
                    told[who.EntityId] = now + 6000;
                    VehiclePickup.Error(who, "pen", size == 0 ? "modernvehicles:pen-toobig" : "modernvehicles:pen-full");
                    continue;
                }
                if (roped) TakeRope(a, who);
                Write(place, a.EntityId);
                Seat(a, place);
                if (a.MountedOn != Places[place]) Write(place, 0);
            }
        }

        static ClothSystem RopeTo(Entity animal, out EntityPlayer holder)
        {
            holder = null;
            int[] ids = animal.GetBehavior<EntityBehaviorRopeTieable>()?.ClothIds?.value;
            if (ids == null || ids.Length == 0) return null;
            var ropes = animal.Api.ModLoader.GetModSystem<ClothManager>();
            foreach (int id in ids)
            {
                ClothSystem rope = ropes?.GetClothSystem(id);
                if (rope == null) continue;
                foreach (ClothPoint end in rope.Ends) if (end.PinnedToEntity is EntityPlayer p && p.Alive) { holder = p; return rope; }
            }
            return null;
        }

        static EntityPlayer Leader(Entity animal, out bool roped)
        {
            roped = RopeTo(animal, out EntityPlayer p) != null && p.Pos.SquareDistanceTo(animal.Pos) < Near * Near;
            return roped ? p : null;
        }

        /// <summary>A player close by with something in the hand that it eats. Wild animals do not come.</summary>
        static EntityPlayer Feeder(Entity animal, IPlayer[] players)
        {
            if (animal.WatchedAttributes.GetInt("generation", 0) < 1 && !(animal.Properties.Attributes?["tamed"].AsBool(false) ?? false)) return null;
            CreatureDiet diet = null;
            foreach (IPlayer p in players)
            {
                ItemStack held = p.InventoryManager?.ActiveHotbarSlot?.Itemstack;
                if (held == null || p.Entity == null || !p.Entity.Alive || p.Entity.MountedOn != null || p.Entity.Pos.SquareDistanceTo(animal.Pos) > Near * Near) continue;
                diet ??= animal.Properties.Attributes?["creatureDiet"].AsObject<CreatureDiet>(null, animal.Code.Domain);
                if (diet == null) return null;
                if (diet.Matches(held)) return p.Entity;
            }
            return null;
        }

        /// <summary>The rope goes back into the hand that led the animal, as if the player had taken it off.</summary>
        static void TakeRope(Entity animal, EntityPlayer who)
        {
            var rope = animal.GetBehavior<EntityBehaviorRopeTieable>();
            for (int i = 0; i < 4 && RopeTo(animal, out EntityPlayer p) is ClothSystem && p == who; i++)
            {
                EnumHandling handled = EnumHandling.PassThrough;
                rope.OnInteract(who, who.Player?.InventoryManager?.ActiveHotbarSlot, new Vec3d(), EnumInteractMode.Interact, ref handled);
            }
        }

        static readonly ConditionalWeakTable<Entity, object> calmed = new ConditionalWeakTable<Entity, object>();

        /// <summary>As long as it stands in the pen it does not graze, flee or attack.</summary>
        static void Calm(EntityAgent a)
        {
            var ai = a.GetBehavior<EntityBehaviorTaskAI>();
            if (ai == null) return;
            ai.TaskManager.StopTasks();
            ai.PathTraverser?.Stop();
            if (calmed.TryGetValue(a, out _)) return;
            calmed.Add(a, new object());
            ai.TaskManager.OnShouldExecuteTask += t => a.MountedOn is not PenPlace || t is AiTaskIdle;
        }

        /// <summary>Off the trailer, where it stands on the ramp.</summary>
        void LetGo(int place, EntityAgent a)
        {
            Write(place, 0);
            out_[a.EntityId] = Trailer.World.ElapsedMilliseconds + 25000;
            if (a.MountedOn == Places[place]) a.TryUnmount(); else Places[place].Clear();
        }

        /// <summary>Server: the trailer goes away: everybody out.</summary>
        public void OpenForAll()
        {
            for (int i = 0; i < Places.Length; i++) if (Places[i].Passenger is EntityAgent a) LetGo(i, a);
        }

        /// <summary>Server: a click on the trailer. The ramp goes up and down; with it down, a click on the pen lets one animal out.</summary>
        public void Use(EntityAgent by, bool ramp)
        {
            if (!GateOpen)
            {
                if (Trailer.Tow is EntityDirtBike tow && EntityTrailer.TooFast(tow)) { VehiclePickup.Error(by, "pen", "modernvehicles:pen-moving"); return; }
                SetGate(true);
                return;
            }
            long[] h = Herd;
            // the ones at the ramp first
            int next = -1;
            if (!ramp) for (int i = 0; i < h.Length; i++) if (h[i] > 0 && Places[i].Passenger != null && (next < 0 || Places[i].Fwd < Places[next].Fwd)) next = i;
            if (next < 0) { SetGate(false); return; }
            Write(next, -h[next]);
            Places[next].Turn(true);
        }

        // ================================================================== client

        float missingTimer;

        /// <summary>Client, every tick: the herd as the server sees it.</summary>
        public void ClientTick(float dt)
        {
            long[] h = Herd;
            bool late = false;
            for (int i = 0; i < h.Length; i++)
            {
                if (h[i] == 0) continue;
                if (Places[i].Passenger == null) late = true;
                else Places[i].Turn(h[i] < 0);
            }
            // an animal that arrived here before the trailer
            if (!late) { missingTimer = 0; return; }
            if ((missingTimer += dt) < 1.5f) return;
            missingTimer = 0;
            for (int i = 0; i < h.Length; i++)
                if (h[i] != 0 && Places[i].Passenger == null && Trailer.World.GetEntityById(Math.Abs(h[i])) is EntityAgent a && a.Alive && a.MountedOn == null) a.TryMount(Places[i]);
        }

        /// <summary>Client, once per frame: they look where they walk.</summary>
        public void FrameUpdate()
        {
            foreach (PenPlace p in Places)
                if (p.Passenger is EntityAgent a) a.BodyYaw = a.Pos.Yaw = p.SeatPosition.Yaw;
        }

        /// <summary>What is in it, for the info box.</summary>
        public void Describe(StringBuilder into)
        {
            var names = new List<string>();
            foreach (long id in Herd) if (id != 0) names.Add(Trailer.World.GetEntityById(Math.Abs(id))?.GetName() ?? "?");
            if (names.Count == 0) { into.AppendLine(Lang.Get("modernvehicles:pen-empty")); return; }
            foreach (var g in names.GroupBy(n => n)) into.AppendLine(g.Count() > 1 ? Lang.Get("modernvehicles:pen-many", g.Count(), g.Key) : g.Key);
        }

        internal static IMountableSeat Resolve(IWorldAccessor world, TreeAttribute tree)
        {
            LivestockPen pen = (world.GetEntityById(tree.GetLong("trailerId")) as EntityTrailer)?.Pen;
            int i = tree.GetInt("place", -1);
            return pen != null && i >= 0 && i < pen.Places.Length ? pen.Places[i] : null;
        }
    }

    /// <summary>
    /// One animal's place in the pen. The way there leads from where the animal stood to the foot of the ramp, up and to its place; the way out
    /// back to the foot. It is worked out from the clock, so it needs no messages.
    /// </summary>
    public sealed class PenPlace : IMountableSeat, IMountable
    {
        public const string MountableClassName = "modernvehiclespen";
        const double Pace = 1.5;

        readonly LivestockPen pen;
        readonly int index;
        public readonly float Fwd, Left;
        EntityAgent who;
        readonly EntityPos seat = new EntityPos();
        readonly Vec3f eye = new Vec3f(0, 1, 0);
        readonly Matrixf mat = new Matrixf();
        readonly EntityControls controls = new EntityControls();

        /// <summary>The way it goes (forward, up, left), its length at every corner, and when it set off. Replaced as a whole: the server reads it from two threads.</summary>
        sealed class Way { public Vec3d[] Points; public double[] At; public long Start; public bool Leaving; public double Length => At[At.Length - 1]; }
        volatile Way way;

        public PenPlace(LivestockPen pen, int index, float fwd, float left)
        {
            this.pen = pen; this.index = index; Fwd = fwd; Left = left;
            SeatId = "pen-" + index;
        }

        EntityTrailer Trailer => pen.Trailer;

        // ================================================================== the way

        Way Make(bool leaving, params Vec3d[] points)
        {
            var at = new double[points.Length];
            for (int i = 1; i < points.Length; i++) at[i] = at[i - 1] + points[i].DistanceTo(points[i - 1]);
            return new Way { Points = points, At = at, Start = Trailer.World.ElapsedMilliseconds, Leaving = leaving };
        }

        double Walked(Way w) => Math.Max(0, (Trailer.World.ElapsedMilliseconds - w.Start) * 0.001 * Pace);

        /// <summary>Where it stands now, forward / up / left of the trailer's middle; dir: the way it looks, angle to the trailer's heading.</summary>
        Vec3d Now(out double dir, out bool walking)
        {
            Way w = way;
            dir = 0; walking = false;
            if (w == null) return new Vec3d(Fwd, pen.Spec.Floor, Left);
            double d = Walked(w);
            int n = w.Points.Length;
            if (d >= w.Length)
            {
                if (w.Leaving) dir = Math.PI; else way = null;
                return w.Points[n - 1].Clone();
            }
            int i = 1;
            while (i < n - 1 && w.At[i] <= d) i++;
            Vec3d a = w.Points[i - 1], b = w.Points[i];
            double t = (d - w.At[i - 1]) / Math.Max(1e-6, w.At[i] - w.At[i - 1]);
            dir = Math.Atan2(b.Z - a.Z, b.X - a.X);
            // the last steps turn it the way the trailer looks
            if (!w.Leaving) dir *= Math.Min(1, (w.Length - d) / 0.6);
            walking = true;
            return new Vec3d(a.X + (b.X - a.X) * t, a.Y + (b.Y - a.Y) * t, a.Z + (b.Z - a.Z) * t);
        }

        Vec3d Foot => new Vec3d(pen.Spec.Fwd0 - pen.Spec.Ramp, 0.05, 0);
        Vec3d Top => new Vec3d(pen.Spec.Fwd0, pen.Spec.Floor, 0);

        public void Turn(bool leave)
        {
            Way w = way;
            if (who == null || leave == (w != null && w.Leaving)) return;
            Vec3d from = Now(out _, out _);
            var home = new Vec3d(Fwd, pen.Spec.Floor, Left);
            bool inside = from.X > pen.Spec.Fwd0 + 0.05;
            way = leave ? inside ? Make(true, from, Top, Foot) : Make(true, from, Foot) : inside ? Make(false, from, home) : Make(false, from, Top, home);
        }

        public bool WalkedOut => way is Way w && w.Leaving && Walked(w) >= w.Length;

        internal void Clear() { who = null; way = null; }

        // ================================================================== getting on and off

        public Entity Passenger => who != null && who.State != EnumEntityState.Despawned && who.MountedOn == this ? who : null;

        public bool CanMount(EntityAgent e) => e is not EntityPlayer && (Passenger == null || Passenger == e);
        public bool CanUnmount(EntityAgent e) => true;

        public void DidMount(EntityAgent e)
        {
            if (who == e && Passenger == e) return;
            who = e;
            BikePose p = Trailer.World.Side == EnumAppSide.Server ? Trailer.FreshPose() : Trailer.Pose;
            double dx = e.Pos.X - p.X, dy = e.Pos.Y - p.BaseY, dz = e.Pos.Z - p.Z, s = Math.Sin(p.Yaw), c = Math.Cos(p.Yaw);
            var from = new Vec3d(dx * s + dz * c, dy, dx * c - dz * s);
            var home = new Vec3d(Fwd, pen.Spec.Floor, Left);
            if (from.SquareDistanceTo(home.X, home.Y, home.Z) < 0.3 || from.Length() > 9) way = null;
            // from the save, or it stands inside already
            else if (from.X > pen.Spec.Fwd0 + 0.1 && from.X < pen.Spec.Fwd1 && Math.Abs(from.Z) < pen.Spec.Left1) way = null;
            else way = from.X < Foot.X ? Make(false, from, Foot, Top, home) : Math.Abs(from.Z) < pen.Spec.Left1 && from.Y > 0.1 ? Make(false, from, Top, home) : Make(false, from, Foot, Top, home);
        }

        public void DidUnmount(EntityAgent e)
        {
            if (who != e) return;
            string walk = Walk(e)?.Code;
            if (walk != null) e.AnimManager?.StopAnimation(walk);
            Vec3d at = Now(out _, out _);
            Clear();
            if (Trailer.World.Side != EnumAppSide.Server || !DoTeleportOnUnmount) return;
            BikePose pose = Trailer.FreshPose();
            // where it is on the ramp, else beside the trailer, else over it
            PenSpec b = pen.Spec;
            foreach (double up in new[] { 0.05, 0.6, 1.1 })
                foreach (var (f, l) in new[] { (at.X < b.Fwd0 ? at.X : b.Fwd0 - b.Ramp, 0.0), (b.Fwd0 - b.Ramp - 0.8, 0), (b.Fwd0 - b.Ramp, 1.2), (b.Fwd0 - b.Ramp, -1.2), (0, b.Left1 + 1.0), (0, b.Left0 - 1.0), (0, 0) })
                {
                    pose.BodyPoint((float)-f, 0, (float)l, out double x, out _, out double z);
                    var p = new Vec3d(x, Trailer.Pos.Y + up, z);
                    if (e.World.CollisionTester.IsColliding(e.World.BlockAccessor, e.CollisionBox, p, false)) continue;
                    e.TeleportTo(p);
                    return;
                }
        }

        // ================================================================== where it stands

        public EntityPos SeatPosition
        {
            get
            {
                bool server = Trailer.World.Side == EnumAppSide.Server;   // read from more than one thread there
                BikePose pose = server ? Trailer.FreshPose() : Trailer.Pose;
                EntityPos into = server ? new EntityPos() : seat;
                into.SetFrom(Trailer.Pos);
                Vec3d at = Now(out double dir, out _);
                pose.BodyPoint((float)-at.X, (float)at.Y, (float)at.Z, out double x, out double y, out double z);
                if (!server) (Trailer.Api as ICoreClientAPI)?.ShiftToView(Trailer, ref x, ref y, ref z);
                into.X = x; into.Y = y; into.Z = z;
                into.Yaw = GameMath.Mod(pose.Yaw + (float)dir, GameMath.TWOPI);
                into.Pitch = 0; into.Roll = 0;
                into.Motion.Set(0, 0, 0);
                return into;
            }
        }

        static AnimationMetaData Walk(EntityAgent e)
        {
            AnimationMetaData m = null;
            e?.Properties?.Client?.AnimationsByMetaCode?.TryGetValue("walk", out m);
            return m;
        }

        public AnimationMetaData SuggestedAnimation
        {
            get { Now(out _, out bool walking); return walking ? Walk(who) : null; }
        }

        public EntityPos Position => SeatPosition;
        public Vec3f LocalEyePos => eye;
        public Matrixf RenderTransform { get { mat.Identity(); return mat; } }
        public Entity Entity => null;
        public Entity OnEntity => null;
        public Entity Controller => null;
        public IMountable MountSupplier => this;
        public IMountableSeat[] Seats => seats ??= new IMountableSeat[] { this };
        IMountableSeat[] seats;
        public SeatConfig Config { get => null; set { } }
        public string SeatId { get; set; }
        public long PassengerEntityIdForInit { get; set; }
        public bool DoTeleportOnUnmount { get; set; } = true;
        public bool CanControl => false;
        public EnumMountAngleMode AngleMode => EnumMountAngleMode.FixateYaw;
        public bool SkipIdleAnimation => false;
        public float FpHandPitchFollow => 1f;
        public EntityControls Controls => controls;
        public EntityControls ControllingControls => null;
        public double StepPitch => 0;
        public bool AnyMounted() => Passenger != null;

        public void MountableToTreeAttributes(TreeAttribute tree)
        {
            tree.SetString("className", MountableClassName);
            tree.SetLong("trailerId", Trailer.EntityId);
            tree.SetInt("place", index);
        }
    }

    static class ViewShift
    {
        /// <summary>
        /// The game draws an animal relative to the camera. Whoever rides on the vehicle in front sees vehicle and trailer relative to their
        /// seat (DirtBikeRenderer.PlaceModel), and the two differ by a little while driving: without this the herd would tremble in the pen.
        /// </summary>
        public static void ShiftToView(this ICoreClientAPI capi, Entity of, ref double x, ref double y, ref double z)
        {
            EntityPlayer me = capi.World.Player?.Entity;
            IMountableSeat mine = me?.MountedOn;
            if (mine?.Entity == null || !BikeRenderClock.AfterPhysicsWindow || DirtBikeRenderer.Root(mine.Entity) != DirtBikeRenderer.Root(of)) return;
            EntityPos s = mine.SeatPosition;
            x += me.CameraPos.X - s.X; y += me.CameraPos.Y - s.InternalY; z += me.CameraPos.Z - s.Z;
        }
    }
}
