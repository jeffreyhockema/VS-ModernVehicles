using System;
using System.Linq;
using DirtBike.Sim;

namespace SimHarness
{
    /// <summary>The motorboat and the jet ski (Boat.cs), with the tuning they ship with.</summary>
    static partial class Tests
    {
        static readonly string[] Boats = { "motorboat", "jetski" };

        /// <summary>Open water with its surface at 0.875 of a block, <paramref name="depth"/> blocks deep; land west of x = 0, level with the top of the water block.</summary>
        static TestTerrain Sea(int depth = 6, Func<int, int, double> floor = null)
            => new FnTerrain("sea", floor ?? ((x, z) => x < 0 ? 1 : 1 - depth), (x, z) => Mat.Soil, (x, z) => (floor?.Invoke(x, z) ?? (x < 0 ? 1 : 0)) < 0.875 ? 0.875 : double.NaN);

        static Ride Afloat(string v, TestTerrain terr, double x, Func<double, BikeState, BikeInput> rider = null, float yaw = Scenarios.East, bool waves = true)
        {
            SimTuning t = Vehicles.Make(v);
            var r = new Ride(terr, t, x, 0.5, yaw, 0.875 - t.HullDraft) { Rider = rider ?? ((a, b) => default) };
            r.Sim.Waves = waves;
            return r;
        }

        static void B1_Floats()
        {
            string info = ""; bool pass = true;
            foreach (string v in Boats)
            {
                double line = 0.875 - Vehicles.Make(v).HullDraft;
                var r = Afloat(v, Sea(), 40); r.Run(20);
                double off = r.S.Max(s => Math.Abs(s.Y - line)), tilt = r.S.Max(s => Math.Max(Math.Abs(s.Pitch), Math.Abs(s.Lean))) * 180 / Math.PI, drift = Math.Abs(r.S.Last().X - 40);
                // nobody there: it comes to rest and costs nothing
                var q = Afloat(v, Sea(), 40, waves: false); q.Run(5);
                // thrown in from above, and put on the bed: it comes up and settles
                var d = new Ride(Sea(), Vehicles.Make(v), 40, 0.5, 0, 5); d.Run(12);
                var u = new Ride(Sea(), Vehicles.Make(v), 40, 0.5, 0, -3); u.Run(12);
                bool ok = AllFinite(r) && off < 0.1 && off > 0.01 && tilt < 3 && drift < 0.1 && q.Sim.AtRest && Math.Abs(q.Sim.Cur.Y - line) < 0.02
                    && Math.Abs(d.Sim.Cur.Y - line) < 0.02 && d.S.Any(s => s.SplashStrength > 4) && Math.Abs(u.Sim.Cur.Y - line) < 0.02;
                info += $"{v}: bobs {F(off, 2)}, {F(tilt, 1)} deg, dropped {F(d.Sim.Cur.Y - line, 2)}, from the bed {F(u.Sim.Cur.Y - line, 2)}, rests {q.Sim.AtRest}; "; pass &= ok;
            }
            Add("B1", "boats: float, bob, come up again, sleep when nobody is there", pass, info.TrimEnd(' ', ';'), "0.01-0.1, < 3 deg, 0, 0, true");
        }

        static void B2_Speeds()
        {
            string info = ""; bool pass = true;
            foreach (string v in Boats)
            {
                SimTuning t = Vehicles.Make(v);
                double Top(bool boost) { var r = Afloat(v, Sea(), 5, (a, s) => new BikeInput { Forward = true, Sprint = boost }); r.Run(25); return r.S.Last().Speed; }
                double n = Top(false), b = Top(true);
                var c = Afloat(v, Sea(), 5, (a, s) => new BikeInput { Forward = a < 12 }); c.Run(12); double x0 = c.S.Last().X; c.Run(30); double coast = c.S.Last().X - x0;
                var back = Afloat(v, Sea(), 60, (a, s) => new BikeInput { Backward = true }); back.Run(12);
                double hump = c.S.Take(300).Max(s => s.Pitch) * 180 / Math.PI, cruise = c.S[700].Pitch * 180 / Math.PI;
                bool ok = Math.Abs(n - t.MaxSpeed) < 0.7 && Math.Abs(b - t.BoostMaxSpeed) < 0.9 && coast > 15 && coast < 70 && Math.Abs(back.S.Last().Speed + t.ReverseMaxSpeed) < 0.5 && hump > 4 && hump < 13 && cruise > 1 && cruise < hump - 1.5;
                info += $"{v}: {F(n, 1)} / {F(b, 1)} b/s, back {F(back.S.Last().Speed, 1)}, runs on {F(coast, 0)}, bow {F(hump, 1)} then {F(cruise, 1)} deg; "; pass &= ok;
            }
            Add("B2", "boats: top speeds, reverse, running on, bow up and planing", pass, info.TrimEnd(' ', ';'), "as tuned, 15-70 blocks, 4-13 deg then flatter");
        }

        static void B3_Turning()
        {
            // full circles at full speed, and turning from standing; a jet ski without throttle goes nearly straight on
            string info = ""; bool pass = true;
            foreach (string v in Boats)
            {
                var r = Afloat(v, Sea(6, (x, z) => -5), 0, (a, s) => new BikeInput { Forward = true, Left = a > 6 }); r.Run(6); int i0 = r.S.Count; r.Run(14);
                var c = r.S.Skip(i0 + 240).ToList(); double wide = c.Max(s => s.X) - c.Min(s => s.X), lean = c.Average(s => s.Lean) * 180 / Math.PI, sp = c.Average(s => s.HSpeed);
                double Turned(Ride q, int from) { double sum = 0; for (int i = from + 1; i < q.S.Count; i++) sum += Math.IEEERemainder(q.S[i].Yaw - q.S[i - 1].Yaw, 2 * Math.PI); return sum * 180 / Math.PI; }
                var st = Afloat(v, Sea(6, (x, z) => -5), 0, (a, s) => new BikeInput { Left = true }); st.Run(4); double still = Turned(st, 0);
                var cut = Afloat(v, Sea(6, (x, z) => -5), 0, (a, s) => new BikeInput { Forward = a < 6, Left = a >= 6 }); cut.Run(6); int k = cut.S.Count - 1; cut.Run(1.5); double off = Turned(cut, k);
                var rv = Afloat(v, Sea(6, (x, z) => -5), 0, (a, s) => new BikeInput { Backward = true, Left = true }); rv.Run(6); double back = Turned(rv, 0);
                bool ok = Turned(r, i0) > 360 && wide > 8 && wide < 45 && lean > 3 && lean < 26 && Math.Abs(still) < 1 && back < -20 && (v == "jetski" ? off < 25 : off > 40);
                info += $"{v}: circle {F(wide, 0)} wide at {F(sp, 1)} b/s, leans {F(lean, 0)} deg, standing {F(still, 0)}, throttle shut {F(off, 0)}, backwards {F(back, 0)} deg; "; pass &= ok;
            }
            Add("B3", "boats: turn, lean into it, need way or thrust", pass, info.TrimEnd(' ', ';'), "8-45 blocks, 3-26 deg, 0, jet ski < 25 / boat > 40, < -20");
        }

        static void B4_Shore()
        {
            // a flat beach level with the top of the water: the bow runs up and the engine pulls it off again; a bank a block higher is a wall
            string info = ""; bool pass = true;
            foreach (string v in Boats)
            {
                SimTuning t = Vehicles.Make(v);
                foreach (double speed in new[] { 3.0, (double)t.BoostMaxSpeed })
                {
                    var r = Afloat(v, Sea(), 40, (a, s) => new BikeInput { Forward = s.Speed < speed && s.X > 3, Sprint = speed > t.MaxSpeed }, Scenarios.East + (float)Math.PI);
                    r.Run(30); double x = r.S.Last().X; double nose = r.S.Max(s => s.Pitch) * 180 / Math.PI;
                    bool inWater = x + t.TailOffset * -1 > 0 && r.Sim.PropInWater;
                    r.Rider = (a, s) => new BikeInput { Backward = true }; r.Run(12); double off = r.S.Last().X;
                    bool ok = AllFinite(r) && (speed > 5 || inWater) && (!inWater || off > x + 5) && Math.Abs(r.S.Last().Speed) < 40;
                    info += $"{v} at {F(speed, 0)}: lies at {F(x, 1)} ({F(nose, 0)} deg), backs off to {F(off, 0)}; "; pass &= ok;
                }
                var w = Afloat(v, Sea(6, (x, z) => x < 0 ? 2 : -5), 40, (a, s) => new BikeInput { Forward = true }, Scenarios.East + (float)Math.PI);
                w.Run(12); double hit = w.S.Last().X;
                info += $"bank stops it at {F(hit, 1)}; "; pass &= hit > t.NoseOffset - 0.3 && hit < t.NoseOffset + 0.6 && w.S.Any(s => s.WallImpact > 3);
            }
            Add("B4", "boats: run up a beach, back off again, stop at a bank", pass, info.TrimEnd(' ', ';'), "back in the water, no way through");
        }

        static void B5_Shallows()
        {
            // one block of water is enough for both; on land without water nothing drives; down a fall and on
            string info = ""; bool pass = true;
            foreach (string v in Boats)
            {
                double line = 0.875 - Vehicles.Make(v).HullDraft;
                var s1 = Afloat(v, Sea(1), 5, (a, s) => new BikeInput { Forward = true }); s1.Run(10);
                var land = new Ride(Terrains.Flat(Mat.Soil), Vehicles.Make(v), 0.5, 0.5, Scenarios.East) { Rider = (a, s) => new BikeInput { Forward = true, Left = true } }; land.Run(6);
                var fall = new FnTerrain("fall", (x, z) => x < 60 ? -5 : -9, null, (x, z) => x < 60 ? 0.875 : -3.125);
                var f = Afloat(v, fall, 5, (a, s) => new BikeInput { Forward = true }); f.Run(12);
                bool ok = s1.S.Last().Speed > 10 && s1.S.Max(s => Math.Abs(s.Y - line)) < 0.3 && Math.Abs(land.S.Last().X - 0.5) < 0.1 && AllFinite(f) && f.S.Last().X > 70 && Math.Abs(f.S.Last().Y - line + 4) < 0.35 && f.S.Any(s => s.SplashStrength > 3);
                info += $"{v}: one deep {F(s1.S.Last().Speed, 1)} b/s, on land {F(land.S.Last().X - 0.5, 2)}, under the fall {F(f.S.Last().Y - line + 4, 2)}; "; pass &= ok;
            }
            Add("B5", "boats: one block of water is enough, land is not, down a waterfall", pass, info.TrimEnd(' ', ';'), "> 10, 0, +-0.35");
        }

        static void B6_Smooth()
        {
            // the seat (camera) line has no jolts, whatever the frame does; the same run gives the same result
            string info = ""; bool pass = true;
            foreach (string v in Boats)
            {
                BikeInput Weave(double a, BikeState s) => new BikeInput { Forward = true, Sprint = a % 9 > 5, Left = a % 4 < 1.5, Right = a % 4 > 2.5 };
                var r = Afloat(v, Sea(6, (x, z) => -5), 0, Weave); r.Run(40);
                double jolt = 0; for (int i = 2; i < r.S.Count; i++) jolt = Math.Max(jolt, Math.Abs(r.S[i].SeatY - 2 * r.S[i - 1].SeatY + r.S[i - 2].SeatY) * 60);
                var r2 = Afloat(v, Sea(6, (x, z) => -5), 0, Weave); r2.Run(40);
                bool same = r.S.Last().X == r2.S.Last().X && r.S.Last().Z == r2.S.Last().Z;
                info += $"{v}: {F(jolt, 2)} b/s per tick, same {same}; "; pass &= jolt < 0.5 && same && AllFinite(r);
            }
            Add("B6", "boats: a smooth line for the camera, repeatable", pass, info.TrimEnd(' ', ';'), "< 0.5, true");
        }

        static void B7_TrailerInTheWater()
        {
            // the trailers' wheels stand on the bed, one block down: the boat on it must float free there, and not on land
            string info = ""; bool pass = true;
            foreach (var (boat, tr) in new[] { ("motorboat", "boattrailer"), ("jetski", "jetskitrailer") })
            {
                double up = Vehicles.Number(tr, "cradle", "y") / 16, draft = Vehicles.Make(boat).HullDraft, free = 0.875 - up - draft;
                info += $"{boat}: {F(free, 2)} free; "; pass &= free > 0.05 && free < 0.5;
            }
            Add("B7", "boat trailers: one block of water lifts the boat off", pass, info.TrimEnd(' ', ';'), "0.05-0.5");
        }

        static void B8_EngineSteady()
        {
            // full throttle, in turns, on boost and down a fall: the engine never touches its limiter, and held straight on its revs stand still
            string info = ""; bool pass = true;
            foreach (string v in Boats)
            {
                EngineSpec spec = EngineTrace.Spec(v);
                (double lim, double lo, double hi, double top) Listen(TestTerrain terr, double x, Func<double, BikeState, BikeInput> rider, double seconds, double from)
                {
                    var r = Afloat(v, terr, x, rider); var e = new EngineAudio(spec); e.Reset();
                    double lim = 0, lo = 1e9, hi = 0, top = 0; int limiter = spec.LayerCount - 1;
                    for (double a = 0; a < seconds; a += r.Dt)
                    {
                        r.Run(r.Dt); BikeState c = r.Sim.Cur;
                        e.Update((float)r.Dt, new EngineInput { Speed = c.Speed, Throttle = c.Throttle, RearSlip = c.RearSlip, EngineLoad = c.EngineLoad, Airborne = c.Airborne, Boosting = c.Boosting, Skimming = c.Skimming, TopSpeed = r.Tuning.BoostMaxSpeed });
                        lim = Math.Max(lim, e.Weight[limiter]); top = Math.Max(top, e.Rpm);
                        if (a > from) { lo = Math.Min(lo, e.Rpm); hi = Math.Max(hi, e.Rpm); }
                    }
                    return (lim, lo, hi, top / spec.RedlineRpm);
                }
                TestTerrain open = Sea(6, (x, z) => -5);
                var n = Listen(open, 0, (a, s) => new BikeInput { Forward = true }, 20, 10);
                var b = Listen(open, 0, (a, s) => new BikeInput { Forward = true, Sprint = true }, 20, 10);
                var w = Listen(open, 0, (a, s) => new BikeInput { Forward = a % 7 < 6, Sprint = a % 9 > 4, Left = a % 4 < 1.5, Right = a % 4 > 2.5 }, 30, 30);
                var f = Listen(new FnTerrain("fall", (x, z) => x < 60 ? -5 : -9, null, (x, z) => x < 60 ? 0.875 : -3.125), 5, (a, s) => new BikeInput { Forward = true, Sprint = true }, 10, 10);
                double lim = Math.Max(Math.Max(n.lim, b.lim), Math.Max(w.lim, f.lim)), top = Math.Max(Math.Max(b.top, w.top), f.top);
                bool ok = lim < 0.001 && top < 0.97 && n.hi / n.lo < 1.01 && b.hi / b.lo < 1.01 && b.lo > n.hi * 1.1;
                info += $"{v}: limiter {F(lim, 2)}, {F(n.lo, 0)}-{F(n.hi, 0)} rpm, boost {F(b.lo, 0)}-{F(b.hi, 0)}, at most {F(100 * top, 0)} %; "; pass &= ok;
            }
            Add("B8", "boats: steady revs at full throttle, never on the limiter", pass, info.TrimEnd(' ', ';'), "0, within 1 %, < 97 % of the redline");
        }
    }
}
