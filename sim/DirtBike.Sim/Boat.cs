using System;

namespace DirtBike.Sim
{
    /// <summary>
    /// How a boat moves (SimTuning.Hull): the motorboat and the jet ski. It shares the state, the collision footprint and the published
    /// <see cref="BikeState"/> with the other vehicles, as the bulldozer does (Crawler.cs); Y is the line of the keel.
    ///   - the hull rests on whatever is higher under it, the ground or the water less its draft, so it floats, runs up a beach with the
    ///     bow first and lies on land with the same few lines;
    ///   - on the water it hangs on a soft spring: it bobs, digs in its stern when it sets off, planes at speed and splashes down behind
    ///     a drop;
    ///   - the engine pushes only where its propeller is under water, and turns the boat by pushing the stern aside: a jet ski
    ///     (<see cref="SimTuning.HullJet"/>) steers with its jet alone and goes straight on without throttle;
    ///   - it slides in turns until the hull has bitten.
    /// </summary>
    public sealed partial class BikeSim
    {
        /// <summary>Set by the host: there is somebody to see the waves, so the boat moves on them (one that nobody drives lies still and may sleep).</summary>
        public bool Waves;
        /// <summary>0..1: how much of the hull lies on ground instead of in water.</summary>
        public double Aground { get; private set; }
        /// <summary>The propeller is under water.</summary>
        public bool PropInWater { get; private set; }

        double waveTime;
        int hullDry, hullAll;

        /// <summary>What carries the hull at this place: the ground or the water, whichever holds it higher.</summary>
        double HullSupport(double x, double z, out bool known)
        {
            SimTuning t = Tuning;
            ColumnInfo c = Surface.Column(x, z, y + 0.3);
            known = c.Loaded && !c.Wall;
            if (!known) return y;
            double ground = c.HasFloor ? c.FloorY : y - 4;
            double water = double.IsNaN(c.LiquidY) ? double.NegativeInfinity : c.LiquidY - t.HullDraft;
            hullAll++;
            if (ground > water) hullDry++;
            return Math.Min(Math.Max(ground, water), y + t.StepHeight + 0.3);
        }

        void HullRest(out double restY, out double restPitch, out double restLean)
        {
            hullDry = hullAll = 0;
            CrawlerRest(out restY, out restPitch, out restLean);
            Aground = hullAll == 0 ? 0 : (double)hullDry / hullAll;
            restPitch = Math.Max(-0.45, Math.Min(0.45, restPitch));
        }

        void HullTick(float dt, in BikeInput input)
        {
            SimTuning t = Tuning;
            Surface.StepHeight = t.StepHeight;
            if (atRest)
            {
                if (input.Any || Waves) atRest = false;
                else
                {
                    restCheck += dt;
                    if (restCheck >= 0.5)
                    {
                        restCheck = 0;
                        HullRest(out double ry, out _, out _);
                        if (Math.Abs(ry - y) > 0.02) { atRest = false; restTimer = 0; }
                    }
                    if (atRest) { LastSubsteps = 0; Rotate(); return; }
                }
            }

            float steerTarget = (input.Left ? 1f : 0f) - (input.Right ? 1f : 0f);
            steer += (steerTarget - steer) * (float)(1 - Math.Exp(-dt * t.SteerResponsiveness));
            bool drive = input.Forward != input.Backward;
            throttle += ((drive ? 1f : 0f) - throttle) * (float)(1 - Math.Exp(-dt * 5));
            boosting = input.Sprint && input.Forward && drive;
            braking = false;
            LookAhead();

            int n = Math.Max(1, Math.Min(t.MaxSubsteps, (int)Math.Ceiling(Math.Max(dt / t.MaxSubstepDt, Math.Max(Math.Abs(vs), Math.Abs(vy)) * dt / t.MaxSubstepTravel) - 1e-9)));
            double h = dt / (double)n;
            for (int i = 0; i < n; i++) HullSubstep(h, input, drive);
            LastSubsteps = n;

            bool still = !input.Any && !Waves && groundMode && Math.Abs(vs) < t.RestSpeed && Math.Abs(vw) < t.RestSpeed && Math.Abs(vy) < t.RestSpeed
                && Math.Abs(pitchRate) < t.RestSpeed && Math.Abs(leanRate) < t.RestSpeed && Math.Abs(yawRate) < 0.01 && Math.Abs(seatV) < t.RestSpeed;
            restTimer = still ? restTimer + dt : 0;
            if (restTimer >= t.RestTime)
            {
                atRest = true; restCheck = 0;
                vx = vz = vy = vs = vw = 0; pitchRate = leanRate = seatV = seatPitchRate = yawRate = 0; rearSlip = 0;
            }

            if (Math.Abs(lx) > 32 || Math.Abs(lz) > 32)
            {
                int sx = (int)Math.Floor(lx), sz = (int)Math.Floor(lz);
                Surface.ShiftOrigin(sx, sz);
                lx -= sx; lz -= sz; jamX -= sx; jamZ -= sz;
            }
            CrawlerWheels();
            Rotate();
        }

        void HullSubstep(double h, in BikeInput input, bool drive)
        {
            SimTuning t = Tuning;
            double hx = Math.Sin(yaw), hz = Math.Cos(yaw), sinP = Math.Sin(pitch);

            // ---- what it lies on
            HullRest(out double restY, out double restPitch, out double restLean);
            double dry = Aground;
            ColumnInfo mid = Surface.Column(lx, lz, y + 0.3), stern = Surface.Column(lx + hx * t.HullProp, lz + hz * t.HullProp, y + 0.3);
            waterDepthAtBike = !mid.Loaded || double.IsNaN(mid.LiquidY) ? 0 : mid.HasFloor ? Math.Max(0, mid.LiquidY - mid.FloorY) : 5;
            PropInWater = stern.Loaded && !double.IsNaN(stern.LiquidY) && stern.LiquidY > y + t.HullProp * sinP + 0.02;
            inDeepWater = skimming = false;
            onWater = groundMode && dry < 0.7;
            for (int i = 0; i < 2; i++) { props[i] = onWater ? t.WaterProps : Surface.Props(lx, lz, out _, out _); water[i] = onWater ? 1 : 0; }

            // ---- up and down
            double fast = Math.Min(1.4, Math.Abs(vs) / Math.Max(1, t.MaxSpeed)), afloat = 1 - dry;
            waveTime += h;
            double wave = 0, wavePitch = 0, waveLean = 0;
            if (Waves && afloat > 0)
            {
                // gentle at rest; at speed the bow slaps over the ripples it crosses
                double chop = Math.Min(1, fast), w1 = 1.9 * waveTime, w2 = 2.7 * waveTime + 1.3;
                wave = afloat * (0.012 * Math.Sin(w1) + 0.010 * Math.Sin(w2) + 0.022 * chop * Math.Sin(9.5 * waveTime));
                wavePitch = afloat * (0.010 * Math.Sin(w1 + 0.9) + 0.012 * chop * Math.Sin(9.5 * waveTime + 0.8));
                waveLean = afloat * 0.014 * Math.Sin(w2 + 2.1) * (1 - 0.5 * chop);
            }
            double plane = Smoothstep((fast - 0.15) / 0.45);
            double line = restY + wave + afloat * plane * t.HullPlane * t.HullDraft;
            bool was = groundMode;
            if (y - line > 0.4) groundMode = false;
            else if (y - line < 0.05) groundMode = true;
            if (groundMode)
            {
                if (!was && vy < -1.5) Splash(-vy + 0.2 * Math.Abs(vs));
                double w = 2 * Math.PI * (dry > 0.3 ? 2.2 : t.HullBob), zeta = dry > 0.3 ? 1 : 0.45;
                vy += Math.Max(-t.Gravity, Math.Min(60, w * w * (line - y) - 2 * zeta * w * vy)) * h;
                y += vy * h;
                // the ground does not give
                if (dry > 0.5 && y < restY - 0.08) { y = restY - 0.08; vy = Math.Max(vy, 0); }
                airTime = 0;
                // the stern digs in while it climbs over its own bow wave, then it lies flatter on the water
                double trim = afloat * t.HullTrim * Math.PI / 180 * (Smoothstep(fast / 0.3) * (1 - 0.6 * plane)) * (vs > 0 ? 1 : -0.5);
                double push = afloat * 0.035 * (engineLoadTarget - 0.3) * (vs >= 0 && input.Forward ? 1 : 0);
                CritDamp(ref pitch, ref pitchRate, restPitch + trim + push + wavePitch, 4.5, h);
            }
            else
            {
                airTime += h;
                vy = Math.Max(-t.MaxFallSpeed, vy - t.Gravity * h);
                y += vy * h;
                CritDamp(ref pitch, ref pitchRate, Math.Max(-0.35, Math.Min(0.3, 0.03 * vy)), 2, h);
            }
            CrawlerWheels();

            // ---- the engine
            double thrust = 0, load = 0;
            double top = boosting ? t.BoostMaxSpeed : t.MaxSpeed, acc = boosting ? t.BoostAcceleration : t.Acceleration;
            if (RoadCap < top) { acc *= Math.Max(0, RoadCap / top); top = Math.Max(1, RoadCap); }
            // enough of it left at the stern to pull it off a beach
            double bite = PropInWater && groundMode ? 1 - 0.5 * dry : 0;
            if (drive && bite > 0)
            {
                thrust = input.Forward ? acc * bite : -(vs > 0.3 ? t.BrakeDeceleration : t.ReverseAcceleration) * bite;
                if (unloadedAhead && thrust * vs >= 0) thrust = 0;
                load = input.Forward ? 0.35 + 0.65 * Math.Max(0, 1 - Math.Max(0, vs) / Math.Max(1, top)) + (boosting ? 0.2 : 0) : 0.4;
            }
            else if (drive) load = 0.15;   // it races in the air
            engineLoadTarget = Math.Min(1, load);
            engineLoad += (engineLoadTarget - engineLoad) * (1 - Math.Exp(-h / 0.2));

            // ---- turning
            double yawBefore = yaw, speed = Math.Abs(vs), low = Math.Min(1, speed / 5), turnRate = t.TurnRateLowSpeed + (t.TurnRateHighSpeed - t.TurnRateLowSpeed) * Math.Min(1, speed / Math.Max(1, t.MaxSpeed));
            double wash = Math.Min(1, Math.Abs(thrust) / Math.Max(1, t.Acceleration));
            // what the water past the hull does, and what the engine does by pushing sideways
            double rudder = (1 - t.HullJet) * low + (1 - (1 - t.HullJet) * low) * (0.12 * low + (0.35 + 0.53 * low) * wash);
            double back = vs < -0.2 || Math.Abs(vs) <= 0.2 && thrust < 0 ? -1 : 1;
            double turn = groundMode ? steer * back * turnRate * rudder * (1 - 0.85 * dry) : yawRate;
            yawRate += (turn - yawRate) * (1 - Math.Exp(-h / 0.3));
            yaw += yawRate * h;
            WrapYaw();
            KeepTurnOutOfWalls(yawBefore);
            hx = Math.Sin(yaw); hz = Math.Cos(yaw);
            yawRateCmd = yawRate;
            double leanMost = t.MaxLeanDegrees * Math.PI / 180;
            double lean0 = groundMode ? afloat * Math.Max(-leanMost, Math.Min(leanMost, t.LeanFactor * Math.Atan(vs * yawRate / Math.Max(1, t.Gravity)))) : 0;
            CritDamp(ref lean, ref leanRate, restLean + lean0 + waveLean, 5, h);

            // ---- along and across, in the water's drag
            vs = vx * hx + vz * hz; vw = vx * hz - vz * hx;
            if (groundMode)
            {
                double c0 = t.CoastDrag, q = Math.Max(0, (acc * 1.0 - c0 * top) / (top * top));
                if (!input.Forward || !drive) q = Math.Max(0, (t.Acceleration - c0 * t.MaxSpeed) / (t.MaxSpeed * t.MaxSpeed));
                if (vs < 0) q = Math.Max(0, (t.ReverseAcceleration - c0 * t.ReverseMaxSpeed) / (t.ReverseMaxSpeed * t.ReverseMaxSpeed));
                double drag = (c0 * Math.Abs(vs) + q * vs * vs) * Math.Max(0.15, afloat) + ObstacleResistance;
                // the bottom of the hull on sand and grass: it slides on for a while, but the engine always gets it off again while its propeller is in the water
                double rub = 20 * dry * dry + 2 * dry;
                if (thrust < 0) rub = Math.Min(rub, 0.6 * -thrust);
                double slow = drag + rub;
                vs += thrust * h;
                vs -= Math.Sign(vs) * Math.Min(Math.Abs(vs), slow * h);
                // the hull carves: most of what it takes from the sideways speed goes on ahead
                double side = vw;
                vw *= Math.Exp(-h * (t.HullGrip + 12 * dry));
                vs = (vs < 0 ? -1 : 1) * Math.Sqrt(vs * vs + 0.8 * afloat * (side * side - vw * vw));
            }
            if (pendingHit > 0)
            {
                vs -= Math.Sign(vs) * Math.Min(Math.Abs(vs), pendingHit);
                Events.ObstacleJolt = Math.Max(Events.ObstacleJolt, pendingHit);
                pendingHit = 0;
            }
            vx = hx * vs + hz * vw; vz = hz * vs - hx * vw;
            slipAngle = speed > 1 ? Math.Atan2(vw, Math.Abs(vs)) : 0;
            // for the wake: how hard the water boils behind it
            rearSlip += (Math.Min(1, wash * (1 - 0.6 * Math.Min(1, speed / Math.Max(1, t.MaxSpeed)))) - rearSlip) * (1 - Math.Exp(-h / 0.2));
            Move(h);
            UpdateHullSpeed(hx, hz);

            CritDamp(ref seatS, ref seatV, y, t.SeatPitchResponse, h);
            if (Math.Abs(seatS - y) > 0.4) seatS = y + 0.4 * Math.Sign(seatS - y);
            seatY = seatS;
            CritDamp(ref seatPitch, ref seatPitchRate, pitch, t.SeatPitchResponse, h);
            supportSlope = chord = tanSlope = 0; surfSpeed = speed; wheelAngle = steer * BikeState.DrawnLock;
        }

        /// <summary>After a wall has taken some of the speed.</summary>
        void UpdateHullSpeed(double hx, double hz)
        {
            vs = vx * hx + vz * hz; vw = vx * hz - vz * hx;
        }
    }
}
