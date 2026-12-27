using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace DirtBike
{
    /// <summary>
    /// The outline of a vehicle model for pointing at it: the model cut into slices across its length and height, each as wide as what is drawn
    /// there, with the gaps in between (windows, the frame of a cage, the arms of a blade) filled. So one can aim at anything one sees of it, hood,
    /// blade or roof, and not at the air beside them. Made once per shape; frame of <see cref="BodyRay"/> (forward, up, left; blocks).
    /// </summary>
    public sealed class VehicleOutline
    {
        public struct Row { public float F0, F1, U0, U1, L0, L1; }

        public const float Cell = 0.25f;
        /// <summary>Group of the bulldozer's blade: goes up and down by itself.</summary>
        const string BladeGroup = "Blade";
        /// <summary>Gaps up to this many cells high are closed.</summary>
        const int Close = 2;

        public Row[] Body, Blade;
        /// <summary>Farthest point from the middle, along the ground.</summary>
        public double Radius;

        static readonly ConditionalWeakTable<Shape, VehicleOutline> made = new ConditionalWeakTable<Shape, VehicleOutline>();

        /// <summary>Null when the model is not there.</summary>
        public static VehicleOutline For(Vintagestory.API.Common.Entities.Entity entity)
        {
            Shape shape = entity?.Properties?.Client?.LoadedShapeForEntity;
            if (shape?.Elements == null) return null;
            VehicleOutline o = made.GetValue(shape, s => new VehicleOutline(s.Elements));
            return o.Body.Length == 0 ? null : o;   // a dedicated server throws the faces of its shapes away
        }

        public VehicleOutline(ShapeElement[] elements)
        {
            var body = new Dictionary<(int, int), (float, float)>(); var blade = new Dictionary<(int, int), (float, float)>();
            foreach (ShapeElement e in elements) Walk(e, Mat4f.Create(), body, blade);
            Body = Rows(body); Blade = Rows(blade);
            foreach (Row[] rows in new[] { Body, Blade })
                foreach (Row r in rows)
                    Radius = Math.Max(Radius, Math.Sqrt(Math.Pow(Math.Max(Math.Abs(r.F0), Math.Abs(r.F1)), 2) + Math.Pow(Math.Max(Math.Abs(r.L0), Math.Abs(r.L1)), 2)));
        }

        static void Walk(ShapeElement e, float[] parent, Dictionary<(int, int), (float, float)> cells, Dictionary<(int, int), (float, float)> blade)
        {
            if (e.Name == BladeGroup) cells = blade;
            if (e.Name != null && e.Name.StartsWith("HideWater", StringComparison.Ordinal)) return;   // the lid that keeps the water out of a boat (never drawn)
            float[] m = Mat4f.Create();
            Mat4f.Mul(m, parent, e.GetLocalTransformMatrix(0));
            if (e.From != null && e.To != null && Drawn(e))
            {
                float sx = (float)(e.To[0] - e.From[0]) / 16f, sy = (float)(e.To[1] - e.From[1]) / 16f, sz = (float)(e.To[2] - e.From[2]) / 16f;
                int nx = Steps(sx), ny = Steps(sy), nz = Steps(sz);
                for (int i = 0; i <= nx; i++)
                    for (int j = 0; j <= ny; j++)
                        for (int k = 0; k <= nz; k++)
                        {
                            float x = sx * i / nx, y = sy * j / ny, z = sz * k / nz;
                            // the model's middle is at 8, 0, 8 and its front looks towards -x
                            float f = 0.5f - (m[0] * x + m[4] * y + m[8] * z + m[12]), u = m[1] * x + m[5] * y + m[9] * z + m[13], l = m[2] * x + m[6] * y + m[10] * z + m[14] - 0.5f;
                            var key = ((int)Math.Floor(f / Cell), (int)Math.Floor(u / Cell));
                            cells[key] = cells.TryGetValue(key, out var w) ? (Math.Min(w.Item1, l), Math.Max(w.Item2, l)) : (l, l);
                        }
            }
            if (e.Children != null) foreach (ShapeElement c in e.Children) Walk(c, m, cells, blade);
        }

        static bool Drawn(ShapeElement e)
        {
            if (e.FacesResolved != null) foreach (ShapeElementFace f in e.FacesResolved) if (f != null) return true;
            return false;
        }

        static int Steps(float size) => Math.Max(1, (int)Math.Ceiling(Math.Abs(size) / (Cell * 0.5f)));

        static Row[] Rows(Dictionary<(int, int), (float, float)> cells)
        {
            var rows = new List<Row>();
            if (cells.Count == 0) return rows.ToArray();
            int f0 = int.MaxValue, f1 = int.MinValue, u0 = int.MaxValue, u1 = int.MinValue;
            foreach (var (f, u) in cells.Keys) { f0 = Math.Min(f0, f); f1 = Math.Max(f1, f); u0 = Math.Min(u0, u); u1 = Math.Max(u1, u); }
            for (int f = f0; f <= f1; f++)
            {
                int last = int.MinValue;
                for (int u = u0; u <= u1; u++)
                {
                    if (!cells.TryGetValue((f, u), out var w)) continue;
                    if (last != int.MinValue && u - last > 1 && u - last - 1 <= Close)
                    {
                        var below = cells[(f, last)];
                        for (int g = last + 1; g < u; g++) cells[(f, g)] = (Math.Max(below.Item1, w.Item1), Math.Min(below.Item2, w.Item2));
                    }
                    last = u;
                }
            }
            for (int u = u0; u <= u1; u++)
                for (int f = f0; f <= f1; f++)
                {
                    if (!cells.TryGetValue((f, u), out var w)) continue;
                    // thin things get a little to aim at
                    float mid = (w.Item1 + w.Item2) / 2, half = Math.Max(0.06f, (w.Item2 - w.Item1) / 2 + 0.02f);
                    if (w.Item2 < w.Item1) half = 0.06f;
                    var r = new Row { F0 = f * Cell, F1 = (f + 1) * Cell, U0 = u * Cell, U1 = (u + 1) * Cell, L0 = mid - half, L1 = mid + half };
                    int n = rows.Count - 1;
                    if (n >= 0 && rows[n].U0 == r.U0 && rows[n].F1 == r.F0 && Math.Abs(rows[n].L0 - r.L0) < 0.05f && Math.Abs(rows[n].L1 - r.L1) < 0.05f)
                    {
                        Row j = rows[n];
                        j.F1 = r.F1; j.L0 = Math.Min(j.L0, r.L0); j.L1 = Math.Max(j.L1, r.L1);
                        rows[n] = j;
                    }
                    else rows.Add(r);
                }
            return rows.ToArray();
        }
    }
}
