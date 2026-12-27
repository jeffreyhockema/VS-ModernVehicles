using System;
using DirtBike.Sim;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace DirtBike
{
    /// <summary>
    /// What a boat does to the water around it (client only): the fans the bow throws to both sides, the white wake behind the stern, the water
    /// boiling over the propeller, the plume of a jet ski, the splash after a jump, a little exhaust, and water rushing along the hull.
    /// It reads only the pose, so it looks the same for boats that other players drive. Rates are particles per second as in VehicleEffects.
    /// </summary>
    public sealed class BoatEffects : IDisposable
    {
        static readonly int[] White = { 0xF2F6F8, 0xE6EEF2, 0xD8E4EC, 0xFFFFFF };
        static readonly int[] WaterDrops = { 0xC9DCE6, 0xDCE9F0, 0xB4CDDB, 0xEFF6FA };
        static readonly int[] Smoke = { 0x8E9092, 0x9C9EA0, 0x808284 };

        readonly ICoreClientAPI capi;
        readonly EntityDirtBike boat;
        readonly BoatSpec spec;
        readonly Random rnd = new Random();
        readonly FxEmitter drops = new FxEmitter(EnumParticleModel.Cube) { Gravity = 13f, DieInLiquid = true, Palette = WaterDrops, Alpha = 215 };
        readonly FxEmitter mist = new FxEmitter(EnumParticleModel.Quad) { Gravity = 3.5f, SizeMin = 0.08f, SizeMax = 0.2f, Wind = 1f, Palette = White, VelocityEvolve = FxEmitter.Drag(2.5f) };
        readonly FxEmitter foam = new FxEmitter(EnumParticleModel.Quad) { Gravity = 0f, SizeMin = 0.08f, SizeMax = 0.2f, Palette = White, Collide = false, VelocityEvolve = FxEmitter.Drag(3f) };
        readonly FxEmitter exhaust = new FxEmitter(EnumParticleModel.Quad) { Gravity = -0.35f, SizeMin = 0.3f, SizeMax = 0.6f, Wind = 1.5f, Palette = Smoke, VelocityEvolve = FxEmitter.Drag(4f) };
        readonly float[] bowAcc, bowMist;
        float wakeAcc, boilAcc, jetAcc, jetMist, smokeAcc;
        double lastX = double.NaN, lastZ, dimY;

        ILoadedSound rush;
        float rushVolume, rushSilent;
        bool rushFailed;

        public BoatEffects(ICoreClientAPI capi, EntityDirtBike boat)
        {
            this.capi = capi; this.boat = boat; spec = boat.Profile.Boat;
            bowAcc = new float[2 * spec.Lines.Length]; bowMist = new float[2 * spec.Lines.Length];
        }

        static float Clamp01(float v) => v < 0 ? 0 : v > 1 ? 1 : v;

        static int Take(ref float acc, float rate, float dt, int most)
        {
            acc += rate * dt;
            int n = (int)acc;
            acc -= n;
            return Math.Min(n, most);
        }

        public void Update(BikePose pose, float dt, DirtBikeConfig cfg)
        {
            if (!(dt > 0) || capi.World.Player?.Entity == null) return;
            SimTuning t = boat.Physics?.Tuning;
            if (t == null) return;
            bool wet = pose.OnWater && boat.CarrierId == 0;
            float speed = Math.Abs(pose.Speed), fast = Clamp01(speed / Math.Max(1, t.MaxSpeed));
            Rush(pose, dt, wet && !pose.Airborne ? Clamp01(speed / 12f) * (0.35f + 0.65f * fast) : 0, 0.85f + 0.35f * fast, cfg.ObstacleSoundVolume);

            dimY = boat.Pos.InternalY - boat.Pos.Y;
            Vec3d cam = capi.World.Player.Entity.CameraPos;
            double dx = pose.X - cam.X, dz = pose.Z - cam.Z, dist = Math.Sqrt(dx * dx + dz * dz);
            // the way of this frame, so that nothing comes in clumps at speed
            float mx = double.IsNaN(lastX) ? 0 : (float)(pose.X - lastX), mz = double.IsNaN(lastX) ? 0 : (float)(pose.Z - lastZ);
            if (mx * mx + mz * mz > 9) mx = mz = 0;
            lastX = pose.X; lastZ = pose.Z;
            if (!cfg.Particles || dist > 110) return;
            float level = Clamp01(capi.Settings.Int.Get("particleLevel", 100) / 100f) * (cfg.EffectsLevel <= 0 ? 0.4f : cfg.EffectsLevel == 1 ? 1f : 1.7f);
            float q = level * (dist < 22 ? 1f : 22f / (float)dist);
            float[] view = capi.Render.CameraMatrixOriginf;
            if (view != null) foreach (FxEmitter e in new[] { mist, foam, exhaust }) { e.CamRightX = view[0]; e.CamRightZ = view[8]; }

            float fx = (float)Math.Sin(pose.Yaw), fz = (float)Math.Cos(pose.Yaw), lx = fz, lz = -fx;
            bool simulated = boat.Physics.LocallySimulated;
            float throttle = simulated ? pose.Throttle : boat.EngineRuns && speed > 0.5f ? 0.6f : 0;
            double water = pose.BaseY + dimY + t.HullDraft * (1 - t.HullPlane * Clamp01((fast - 0.15f) / 0.45f)) + 0.05;
            if (wet && !pose.Airborne)
            {
                // ---- the bow
                float half = t.FootprintHalfWidth;
                if (speed > 1.5f)
                    for (int i = 0; i < bowAcc.Length; i++)
                    {
                        int s = (i & 1) == 0 ? 1 : -1;
                        float ahead = spec.Lines[i / 2], own = i / 2 == 0 ? 1f : 0.55f;
                        // the inner side of a turn digs in
                        float lean = 1 + 1.6f * s * pose.Lean * -1;
                        float f = ahead - 0.7f * fast, side = half * (i / 2 == 0 ? 0.45f + 0.35f * fast : 0.95f);
                        float o = s * (1.1f + 3.6f * fast), vx = lx * o + fx * pose.Speed * 0.35f, vz = lz * o + fz * pose.Speed * 0.35f, up = 0.9f + 2.6f * fast;
                        double x = pose.X + fx * f + lx * s * side, z = pose.Z + fz * f + lz * s * side;
                        int n = Take(ref bowAcc[i], speed * 4f * own * lean * spec.Spray * q, dt, 32);
                        if (n > 0)
                        {
                            Along(drops, x, water, z, mx, mz);
                            drops.JitterH = 0.14f; drops.JitterV = 0.06f; drops.Throw(vx, up, vz);
                            Spread(drops, 0.4f, 1.25f, 0.5f, 0.4f);
                            drops.Life = 0.45f; drops.LifeAdd = 0.6f; drops.SizeMin = 0.35f; drops.SizeMax = 1.05f;
                            drops.Emit(capi, n);
                        }
                        n = Take(ref bowMist[i], speed * 8f * own * lean * spec.Spray * q, dt, 50);
                        if (n > 0)
                        {
                            Along(mist, x, water, z, mx, mz);
                            mist.JitterH = 0.15f; mist.JitterV = 0.06f; mist.Throw(vx * 0.9f, up * 0.6f, vz * 0.9f);
                            Spread(mist, 0.5f, 1.2f, 0.4f, 0.3f);
                            mist.Grow = 0.1f + 0.14f * fast; mist.Life = 0.3f; mist.LifeAdd = 0.45f; mist.Alpha = (int)(75 + 50 * fast);
                            mist.Emit(capi, n);
                        }
                    }

                // ---- the wake: a white trail that spreads to both sides and lies on the water for a while
                pose.BodyPoint((spec.PropX - 8) / 16f, 0, (spec.PropZ - 8) / 16f, out double px, out _, out double pz);
                int w = Take(ref wakeAcc, (speed > 0.8f ? 20 + 28f * speed : 0) * q, dt, 110);
                if (w > 0)
                {
                    double stern = t.TailOffset;
                    Along(foam, pose.X + fx * stern, water - 0.03, pose.Z + fz * stern, mx, mz);
                    foam.JitterH = 0.75f * half; foam.JitterV = 0.03f; foam.Throw(0, 0, 0);
                    Spread(foam, 0, 1, 0.35f + 1.1f * fast, 0.02f);
                    foam.Grow = 0.1f + 0.12f * fast; foam.Life = 1.4f; foam.LifeAdd = 1.8f; foam.Alpha = (int)(60 + 60 * fast);
                    foam.Emit(capi, w);
                }

                // ---- over the propeller
                float boil = simulated ? Math.Max(pose.RearSlip, 0.35f * throttle) : 0.35f * throttle;
                int b = Take(ref boilAcc, 120 * boil * q, dt, 24);
                if (b > 0)
                {
                    float back = pose.Speed < -0.3f ? 1 : -1;
                    Along(mist, px, water, pz, mx, mz);
                    mist.JitterH = 0.22f; mist.JitterV = 0.04f; mist.Throw(fx * back * 1.6f, 0.9f, fz * back * 1.6f);
                    Spread(mist, 0.4f, 1.2f, 0.6f, 0.3f);
                    mist.Grow = 0.12f; mist.Life = 0.35f; mist.LifeAdd = 0.45f; mist.Alpha = 95;
                    mist.Emit(capi, b);
                }

                // ---- a jet ski's plume
                float jet = spec.Rooster * throttle * Clamp01((speed - 3) / 10f);
                if (jet > 0.02f)
                {
                    int n = Take(ref jetAcc, 130 * jet * q, dt, 26);
                    float tx = -fx * (1.5f + 2 * fast) + fx * pose.Speed * 0.25f, tz = -fz * (1.5f + 2 * fast) + fz * pose.Speed * 0.25f;
                    if (n > 0)
                    {
                        Along(drops, px, water, pz, mx, mz);
                        drops.JitterH = 0.1f; drops.JitterV = 0.05f; drops.Throw(tx, 4.2f + 3.4f * fast, tz);
                        Spread(drops, 0.6f, 1.15f, 0.45f, 0.5f);
                        drops.Life = 0.7f; drops.LifeAdd = 0.6f; drops.SizeMin = 0.35f; drops.SizeMax = 1f;
                        drops.Emit(capi, n);
                    }
                    n = Take(ref jetMist, 280 * jet * q, dt, 50);
                    if (n > 0)
                    {
                        Along(mist, px, water, pz, mx, mz);
                        mist.JitterH = 0.12f; mist.JitterV = 0.05f; mist.Throw(tx, 3.4f + 2.6f * fast, tz);
                        Spread(mist, 0.5f, 1.1f, 0.4f, 0.4f);
                        mist.Grow = 0.2f; mist.Life = 0.45f; mist.LifeAdd = 0.45f; mist.Alpha = 85;
                        mist.Emit(capi, n);
                    }
                }
            }
            if (boat.EngineRuns && boat.CarrierId == 0)
            {
                VehicleProfile v = boat.Profile;
                int n = Take(ref smokeAcc, (2.5f + 5f * throttle) * v.Smoke * q, dt, 4);
                if (n > 0)
                {
                    pose.BodyPoint((v.ExhaustX - 8) / 16f, v.ExhaustY / 16f, (v.ExhaustZ - 8) / 16f, out double x, out double y, out double z);
                    Along(exhaust, x, Math.Max(y + dimY, water), z, 0, 0);
                    exhaust.JitterH = 0.05f; exhaust.JitterV = 0.03f; exhaust.Throw(-fx * 0.8f + fx * pose.Speed * 0.5f, 0.35f, -fz * 0.8f + fz * pose.Speed * 0.5f);
                    Spread(exhaust, 0.6f, 1.2f, 0.15f, 0.1f);
                    exhaust.Grow = 1.6f; exhaust.Life = 0.5f; exhaust.LifeAdd = 0.5f; exhaust.Alpha = 45;
                    exhaust.Emit(capi, n);
                }
            }
        }

        /// <summary>Back on the water after a jump, or pushed in.</summary>
        public void OnSplash(BikePose pose, float strength, DirtBikeConfig cfg)
        {
            if (!cfg.Particles) return;
            float s = Clamp01(strength / 14f), half = boat.Physics?.Tuning.FootprintHalfWidth ?? 0.7f;
            foreach (FxEmitter e in new[] { drops, mist })
            {
                Along(e, pose.X, pose.BaseY + boat.Pos.InternalY - boat.Pos.Y + 0.3, pose.Z, 0, 0);
                e.JitterH = 0.5f; e.JitterV = 0.1f; e.Throw((float)Math.Sin(pose.Yaw) * pose.Speed * 0.3f, 1.5f + 3.5f * s, (float)Math.Cos(pose.Yaw) * pose.Speed * 0.3f);
                e.SpeedMin = 0.5f; e.SpeedMax = 1.2f; e.SpreadH = 0.5f; e.SpreadV = 0.5f;
                e.RingRadius = half; e.RadialMin = 1.2f; e.RadialMax = 2f + 3f * s;
            }
            drops.Life = 0.6f; drops.LifeAdd = 0.7f; drops.SizeMin = 0.4f; drops.SizeMax = 1.2f;
            drops.Emit(capi, (int)(24 + 60 * s));
            mist.Grow = 0.25f; mist.Life = 0.5f; mist.LifeAdd = 0.6f; mist.Alpha = 95;
            mist.Emit(capi, (int)(20 + 48 * s));
        }

        static void Along(FxEmitter e, double x, double y, double z, float mx, float mz)
        {
            e.Ax = x - mx; e.Ay = e.By = y; e.Az = z - mz;
            e.Bx = x; e.Bz = z;
        }

        static void Spread(FxEmitter e, float min, float max, float h, float v)
        {
            e.SpeedMin = min; e.SpeedMax = max; e.SpreadH = h; e.SpreadV = v;
            e.RadialMin = e.RadialMax = e.RingRadius = 0;
        }

        void Rush(BikePose pose, float dt, float want, float pitch, float master)
        {
            rushVolume += (want - rushVolume) * (1 - (float)Math.Exp(-dt * 5));
            float vol = Math.Min(1f, rushVolume * master);
            if (vol < 0.01f)
            {
                rushSilent += dt;
                if (rush == null) return;
                rush.SetVolume(0);
                if (rushSilent > 0.5f && rush.IsPlaying) rush.Stop();
                if (rushSilent > 6) { rush.Dispose(); rush = null; }
                return;
            }
            rushSilent = 0;
            if (rush == null)
            {
                if (rushFailed) return;
                rush = capi.World.LoadSound(new SoundParams
                {
                    Location = new AssetLocation("game:sounds/raft-moving.ogg"), ShouldLoop = true, DisposeOnFinish = false,
                    Position = new Vec3f((float)pose.X, (float)pose.BaseY, (float)pose.Z), Range = 32, ReferenceDistance = 3, Volume = 0, SoundType = EnumSoundType.Entity,
                });
                if (rush == null) { rushFailed = true; return; }
            }
            rush.SetPosition((float)pose.X, (float)pose.BaseY + 0.3f, (float)pose.Z);
            rush.SetPitch(pitch);
            rush.SetVolume(vol);
            if (!rush.IsPlaying) rush.Start();
        }

        public void Dispose() { rush?.Stop(); rush?.Dispose(); rush = null; }
    }
}
