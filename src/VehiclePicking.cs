using System;
using HarmonyLib;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.Common;

namespace DirtBike
{
    /// <summary>A vehicle or trailer that knows what a ray meets first on it as it is drawn.</summary>
    public interface IPickable
    {
        /// <param name="near">Where along the ray (0..1 of its length).</param>
        /// <param name="box">Selection box index.</param>
        bool Pick(Ray ray, out double near, out int box);
    }

    /// <summary>
    /// What the player points at, when it is one of our vehicles. The game only asks entities whose middle is within the player's reach
    /// (4.5 blocks) and compares them by their middles: the blade of a bulldozer, the back of a pickup or the drawbar of a travel
    /// trailer were out of reach although one stood right in front of them, and whatever was behind got selected instead. After the
    /// game's own search this one looks at every vehicle near enough and takes the nearest surface.
    /// </summary>
    public static class VehiclePicking
    {
        const string HarmonyId = "modernvehicles.picking";
        static Harmony harmony;
        static ICoreClientAPI capi;

        public static void Apply(ICoreClientAPI api)
        {
            Remove();
            capi = api;
            try
            {
                var target = AccessTools.Method(typeof(GameMain), "RayTraceForSelection", new[] { typeof(IWorldIntersectionSupplier), typeof(Ray),
                    typeof(BlockSelection).MakeByRefType(), typeof(EntitySelection).MakeByRefType(), typeof(BlockFilter), typeof(EntityFilter) });
                if (target == null) { api.Logger.Warning("[modernvehicles] GameMain.RayTraceForSelection not found; the ends of long vehicles may be out of reach."); return; }
                harmony = new Harmony(HarmonyId);
                harmony.Patch(target, postfix: new HarmonyMethod(typeof(VehiclePicking), nameof(Postfix)));
            }
            catch (Exception e)
            {
                api.Logger.Warning("[modernvehicles] Could not patch the selection ({0}); the ends of long vehicles may be out of reach.", e.Message);
                harmony = null;
            }
        }

        public static void Remove()
        {
            capi = null;
            if (harmony == null) return;
            try { harmony.UnpatchAll(HarmonyId); } catch { }
            harmony = null;
        }

        static void Postfix(GameMain __instance, Ray ray, ref BlockSelection blockSelection, ref EntitySelection entitySelection, EntityFilter efilter)
        {
            ICoreClientAPI api = capi;
            // the server of a single player game goes through the same method
            if (api == null || ray == null || !ReferenceEquals(__instance, api.World)) return;
            try { Look(api, ray, ref blockSelection, ref entitySelection, efilter); }
            catch (Exception e)
            {
                capi = null;
                api.Logger.Error("[modernvehicles] Selecting vehicles switched back to the game's own way after an error: {0}", e);
            }
        }

        static void Look(ICoreClientAPI api, Ray ray, ref BlockSelection blockSelection, ref EntitySelection entitySelection, EntityFilter efilter)
        {
            double reach = ray.Length, best = double.PositiveInfinity;
            Entity found = null; int index = 0;
            Entity mount = api.World.Player?.Entity?.MountedOn?.Entity;
            foreach (Entity e in api.World.LoadedEntities.Values)
            {
                if (e is not IPickable p || e == mount || !e.Alive || efilter != null && !efilter(e)) continue;
                double dx = e.Pos.X - ray.origin.X, dz = e.Pos.Z - ray.origin.Z, far = reach + (VehicleOutline.For(e)?.Radius ?? 0) + 1;
                if (dx * dx + dz * dz > far * far || Math.Abs(e.Pos.InternalY - ray.origin.Y) > reach + 6) continue;
                if (!p.Pick(ray, out double near, out int box) || near >= best) continue;
                best = near; found = e; index = box;
            }
            if (found == null) return;
            double at = best * reach;
            if (entitySelection != null && (entitySelection.Entity is not IPickable || entitySelection.Entity == mount) && Distance(ray, entitySelection.Position, entitySelection.HitPosition) <= at) return;
            if (blockSelection != null)
            {
                BlockPos b = blockSelection.Position;
                double there = Distance(ray, new Vec3d(b.X, b.InternalY, b.Z), blockSelection.HitPosition);
                if (there < at && !(at - there < 1.5 && InTheWay(api, blockSelection, found))) return;
            }
            Vec3d d = ray.dir;
            blockSelection = null;
            entitySelection = new EntitySelection
            {
                Entity = found, SelectionBoxIndex = index, Position = found.Pos.XYZ,
                Face = BlockFacing.FromVector(-d.X, -d.Y, -d.Z),
                HitPosition = new Vec3d(ray.origin.X + d.X * best - found.Pos.X, ray.origin.Y + d.Y * best - found.Pos.Y, ray.origin.Z + d.Z * best - found.Pos.Z),
            };
        }

        static double Distance(Ray ray, Vec3d pos, Vec3d hit)
        {
            double x = pos.X + hit.X - ray.origin.X, y = pos.Y + hit.Y - ray.origin.Y, z = pos.Z + hit.Z - ray.origin.Z;
            return Math.Sqrt(x * x + y * y + z * z);
        }

        /// <summary>Tall grass and ferns right in front of a vehicle do not hide it from an empty hand (nor from a can that is meant for it).</summary>
        static bool InTheWay(ICoreClientAPI api, BlockSelection sel, Entity vehicle)
        {
            string path = (sel.Block ?? api.World.BlockAccessor.GetBlock(sel.Position))?.Code?.Path;
            if (path == null || !(path.StartsWith("tallgrass") || path.StartsWith("tallfern") || path.StartsWith("fern-"))) return false;
            ItemStack held = api.World.Player?.InventoryManager?.ActiveHotbarSlot?.Itemstack;
            return held == null || vehicle is EntityDirtBike v && v.Fuel != null && v.Fuel.Takes(held);
        }
    }
}
