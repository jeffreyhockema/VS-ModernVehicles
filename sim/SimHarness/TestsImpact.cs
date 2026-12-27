using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using DirtBike.Sim;

namespace SimHarness
{
    static partial class Tests
    {
        static double MassOf(string vehicle)
        {
            Match m = Regex.Match(File.ReadAllText(Vehicles.PathOf(vehicle)), @"\bmass\s*:\s*([\d.]+)");
            if (!m.Success) throw new InvalidDataException(vehicle + " has no mass");
            return double.Parse(m.Groups[1].Value, System.Globalization.CultureInfo.InvariantCulture);
        }

        static double Share(string vehicle, string animal, double speed)
        {
            double mv = MassOf(vehicle), ma = Impact.AnimalMass(animal, 1, 1);
            return Impact.Hurt(Impact.AnimalGain(speed, mv, ma), ma);
        }

        /// <summary>SimHarness --impact: the table to tune by (share of the full health lost in one hit, 100 % and more kills).</summary>
        public static void ImpactTable()
        {
            string[] animals = { "chicken-hen", "hare-european-adult-male", "wolf-eurasian-adult-male", "deer-whitetail-adult-male", "bear-black-adult-male", "bear-brown-adult-male", "deer-moose-adult-male", "drifter-normal" };
            var sb = new StringBuilder("vehicle      kg  b/s ");
            foreach (string a in animals) sb.Append(string.Join("-", a.Split('-').Take(2)).PadLeft(15));
            foreach (string v in Vehicles.Names.Concat(new[] { "tractor", "bulldozer" }))
            {
                double top = Vehicles.Make(v).MaxSpeed;
                foreach (double s in new[] { 0.5 * top, top })
                {
                    sb.Append($"\n{v,-11}{MassOf(v),5:F0}{s,5:F1} ");
                    foreach (string a in animals) sb.Append($"{100 * Share(v, a, s),14:F0}%");
                }
            }
            Console.WriteLine(sb);
        }

        static void I1_Harmless()
        {
            // the heaviest vehicle at a brisk walk, and the bulldozer with its blade down
            double worst = Vehicles.Names.Concat(new[] { "tractor", "bulldozer" }).Max(v => Share(v, "chicken-hen", 4));
            double work = Share("bulldozer", "hare-european-adult-male", Vehicles.Make("bulldozer").WorkSpeed);
            Add("I1", "animals: walking pace only shoves", worst == 0 && work < 0.05, $"4 b/s {100 * worst:F0} %, bulldozer at work on a hare {100 * work:F0} %", "0 %, < 5 %");
        }

        static void I2_BearAndMoose()
        {
            double bike = Share("dirtbike", "bear-brown-adult-male", 28), cart = Share("golfcart", "bear-brown-adult-male", Vehicles.Make("golfcart").MaxSpeed);
            double moose = Share("dirtbike", "deer-moose-adult-male", 28), pickup = Share("pickup", "bear-brown-adult-male", 25);
            double boosted = new[] { "dirtbike", "enduro", "atv", "clunker" }.Max(v => Share(v, "bear-brown-adult-male", Vehicles.Make(v).BoostMaxSpeed));
            Add("I2", "animals: bikes and carts don't kill a bear", bike > 0 && bike < 0.3 && cart < 0.15 && moose < 0.2 && boosted < 1 && pickup > 0.5 && pickup < 1,
                $"bike {100 * bike:F0} %, golf cart {100 * cart:F0} %, bike on moose {100 * moose:F0} %, bikes flat out {100 * boosted:F0} %, pickup at 25 {100 * pickup:F0} %", "bruises; pickup 50..99 %");
        }

        static void I3_SmallAndMedium()
        {
            double hare = Share("dirtbike", "hare-european-adult-male", 14), hen = Share("golfcart", "chicken-hen", Vehicles.Make("golfcart").MaxSpeed);
            double deer = Share("pickup", "deer-whitetail-adult-male", 25), wolf = Share("pickup", "wolf-eurasian-adult-male", 25), atvWolf = Share("atv", "wolf-eurasian-adult-male", 14);
            Add("I3", "animals: small ones die, a pickup kills deer and wolf", hare >= 1 && hen >= 1 && deer >= 1 && wolf >= 1 && atvWolf > 0.15 && atvWolf < 0.9,
                $"bike/hare {100 * hare:F0} %, cart/hen {100 * hen:F0} %, pickup/deer {100 * deer:F0} %, pickup/wolf {100 * wolf:F0} %, ATV at 14/wolf {100 * atvWolf:F0} %", ">= 100 %, ATV 15..90 %");
        }

        static void I4_Slow()
        {
            double worst = 0;
            foreach (string v in new[] { "bulldozer", "tractor" })
                foreach (string a in new[] { "wolf-eurasian-adult-male", "deer-whitetail-adult-male", "bear-brown-adult-male" }) worst = Math.Max(worst, Share(v, a, Vehicles.Make(v).MaxSpeed));
            Add("I4", "animals: bulldozer and tractor shove", worst < 0.25, $"worst {100 * worst:F0} %", "< 25 %");
        }

        static void I5_Momentum()
        {
            double mv = MassOf("dirtbike"), bear = Impact.AnimalMass("bear-brown-adult-male", 1, 1), loss = Impact.VehicleLoss(20, mv, bear), gain = Impact.AnimalGain(20, mv, bear);
            double truck = Impact.VehicleLoss(20, MassOf("pickup"), Impact.AnimalMass("hare-european-adult-male", 1, 1));
            // and the vehicle's simulation takes it: a bike at speed loses about that much
            double before = 0, after = 0; bool hit = false;
            var r = new Ride(Terrains.Flat(Mat.Soil), Vehicles.Make("dirtbike"), 0.5, 0.5, Scenarios.East);
            r.WithSpeed(20);
            r.Rider = (time, s) =>
            {
                if (!hit && time >= 1) { before = r.Sim.Cur.Speed; r.Sim.ObstacleHit((float)(loss * before / 20)); hit = true; }
                return default;
            };
            r.Run(1.5);
            after = r.S[^1].Speed;
            double lost = (before - after) / before;
            Add("I5", "animals: a bear stops a bike, a hare not a pickup", hit && Math.Abs(loss + gain - 20) < 1e-9 && loss > 10 && truck < 0.1 && lost > 0.5 && lost < 0.8,
                $"bike -{loss:F1} of 20 b/s (in the simulation -{100 * lost:F0} %), pickup -{truck:F2}", "> 10, 50..80 %, < 0.1");
        }

        static void I6_Masses()
        {
            double other = Impact.AnimalMass(null, 1.1, 1.1), baby = Impact.AnimalMass("wolf-eurasian-baby-male", 1, 1), nan = Impact.AnimalMass(null, double.NaN, 1), hen = Impact.AnimalMass("chicken-baby", 1, 1);
            double edge = Impact.Square(1.3, 1, 0.6), full = Impact.Square(0.9, 1, 0.6), miss = Impact.Square(3, 1, 0.6);
            bool finite = double.IsFinite(Impact.Hurt(double.NaN, 5)) && Impact.Hurt(-5, 5) == 0 && Impact.AnimalGain(-3, 100, 5) == 0;
            Add("I6", "animals: masses and glancing hits", other > 60 && other < 120 && Math.Abs(baby - 9) < 1e-9 && nan == 0.3 && hen == 0.3 && full == 1 && Math.Abs(edge - 0.7) < 1e-9 && miss == 0.4 && finite,
                $"unknown deer-sized {other:F0} kg, wolf pup {baby:F0} kg, edge {edge:F2}", "60..120, 9, 0.70");
        }
    }
}
