using System;

namespace DirtBike.Sim
{
    /// <summary>
    /// What happens when a vehicle hits an animal: two bodies that stay together for a moment. The animal takes on the share of the closing
    /// speed that the masses give it, the vehicle loses the rest, and what hurts the animal is the square of the speed it takes on. So a light
    /// bike bruises a bear and is stopped by it, while a pickup at the same speed nearly kills it. Speeds in blocks/s, masses in kg.
    /// </summary>
    public static class Impact
    {
        /// <summary>Up to this change of speed it is only a shove: nobody gets hurt at a walking pace.</summary>
        public const double Harmless = 4;
        /// <summary>Less than this share of the health is not worth a hurt animal.</summary>
        public const double LeastShare = 0.02;

        static readonly (string code, double kg)[] Known =
        {
            ("bear-black", 120), ("bear-brown", 280), ("bear-polar", 420), ("bear-sun", 60), ("bear-panda", 110), ("bear", 200),
            ("deer-moose", 420), ("deer-elk", 300), ("tameddeer", 300), ("semitameddeer", 300), ("deer-caribou", 130), ("deer-marsh", 110),
            ("deer-pudu", 9), ("deer-water", 14), ("deer-redbrocket", 35), ("deer-pampas", 35), ("deer", 75),
            ("goat-muskox", 300), ("goat-takingold", 250), ("goat", 60), ("gazelle", 25), ("sheep-mouflon", 45), ("sheep", 90),
            ("pig-eurasian-elder", 180), ("pig", 85), ("wolf", 45), ("hyena", 55), ("fox", 6), ("raccoon", 7), ("hare", 4), ("chicken-baby", 0.3), ("chicken", 2.5),
            ("drifter-double-headed", 110), ("drifter", 70), ("shiver", 80), ("bowtorn", 75), ("locust", 40), ("bellmini", 15), ("bell", 150),
        };

        /// <summary>
        /// Mass of a creature: the game's own animals by their code (null for those of other mods), everything else by the size of its box.
        /// The weights in the game's files are placeholders (a bear weighs 1, most others 10).
        /// </summary>
        public static double AnimalMass(string code, double width, double height)
        {
            if (code != null)
                foreach (var (c, kg) in Known)
                    if (code.StartsWith(c, StringComparison.Ordinal) && (code.Length == c.Length || code[c.Length] == '-'))
                        return c != "chicken-baby" && code.Contains("-baby") ? 0.2 * kg : kg;
            double m = 70 * width * width * height;
            return m > 0.3 ? Math.Min(m, 2000) : 0.3;   // (NaN: 0.3)
        }

        /// <summary>The speed the animal takes on.</summary>
        public static double AnimalGain(double closing, double vehicle, double animal) => Math.Max(0, closing) * vehicle / (vehicle + animal);

        /// <summary>The speed the vehicle loses.</summary>
        public static double VehicleLoss(double closing, double vehicle, double animal) => Math.Max(0, closing) * animal / (vehicle + animal);

        /// <summary>Share of its full health the animal loses when it takes on this speed (1 and more kills). Big animals stand more than small ones.</summary>
        public static double Hurt(double gain, double animal)
        {
            if (!(gain > Harmless)) return 0;
            double s = (gain - Harmless) / (9.5 * Math.Pow(animal / 10, 0.25));
            s *= s;
            return s < LeastShare ? 0 : s;
        }

        /// <summary>
        /// How squarely the animal is hit: 1 in the full width of the vehicle, less the more only its edge is touched. <paramref name="beside"/>:
        /// its middle from the line of the vehicle; both widths are halves.
        /// </summary>
        public static double Square(double beside, double vehicleHalf, double animalHalf)
        {
            double over = Math.Abs(beside) - vehicleHalf;
            if (over <= 0) return 1;
            return over >= animalHalf ? 0.4 : 1 - 0.6 * over / Math.Max(1e-6, animalHalf);
        }
    }
}
