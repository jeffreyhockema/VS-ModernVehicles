using System;
using System.Collections.Generic;
using HarmonyLib;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace DirtBike
{
    /// <summary>
    /// Getting up in the parked travel trailer. The game puts whoever leaves a bed on the first free block beside it, by compass
    /// direction. The walls of the trailer are thin, so the block of a wall counts as free and one woke up outside. Here it is the
    /// nearest free place on the floor inside, for every bed standing in the trailer, the game's own as well.
    /// </summary>
    public static class TravelBeds
    {
        const string Id = "modernvehicles.travelbeds";
        static Harmony harmony;

        /// <summary>Server only: it alone moves players.</summary>
        public static void Apply(ICoreAPI api)
        {
            if (api.Side != EnumAppSide.Server || harmony != null) return;
            try
            {
                var target = AccessTools.Method(typeof(BlockEntityBed), nameof(BlockEntityBed.DidUnmount));
                if (target == null || AccessTools.Field(typeof(BlockEntityBed), "blockBroken") == null)
                {
                    api.Logger.Warning("[modernvehicles] BlockEntityBed.DidUnmount not found: one may wake up outside the travel trailer.");
                    return;
                }
                var h = new Harmony(Id);
                h.Patch(target, prefix: new HarmonyMethod(typeof(TravelBeds), nameof(Before)), postfix: new HarmonyMethod(typeof(TravelBeds), nameof(After)));
                harmony = h;
            }
            catch (Exception e) { api.Logger.Warning("[modernvehicles] Travel trailer beds: {0}", e.Message); }
        }

        public static void Remove(EnumAppSide side)
        {
            if (side != EnumAppSide.Server) return;
            try { harmony?.UnpatchAll(Id); } catch { }
            harmony = null;
        }

        /// <summary>A bed that has just been broken leaves the sleeper where they are; told so, the game's own search is skipped.</summary>
        static void Before(BlockEntityBed __instance, EntityAgent entityAgent, ref bool ___blockBroken, out Vec3d __state)
        {
            __state = null;
            if (___blockBroken || entityAgent?.World?.Side != EnumAppSide.Server) return;
            __state = WakeSpot(entityAgent, __instance.Pos, __instance.Block);
            if (__state != null) ___blockBroken = true;
        }

        static void After(EntityAgent entityAgent, ref bool ___blockBroken, Vec3d __state)
        {
            if (__state == null) return;
            ___blockBroken = false;
            entityAgent.TeleportTo(__state);
        }

        /// <summary>Where to stand beside a bed in the travel trailer; null = the bed is not in one, or it is full to the door.</summary>
        static Vec3d WakeSpot(EntityAgent who, BlockPos head, Block bed)
        {
            IBlockAccessor ba = who.World.BlockAccessor;
            if (!SiteAround(ba, head, out TravelSite site)) return null;
            BlockPos feet = head.AddCopy(BlockFacing.FromCode(bed.LastCodePart()) ?? BlockFacing.NORTH), door = site.Cell(2, 1, -1);
            static int Apart(BlockPos a, BlockPos b) => Math.Abs(a.X - b.X) + Math.Abs(a.Z - b.Z);

            // beside the bed; of two such places the one nearer to the door
            var cells = new List<(int cost, BlockPos p)>();
            for (int i = 0; i < TravelSite.InI; i++)
                for (int k = 0; k < TravelSite.InK; k++)
                {
                    BlockPos p = site.Cell(i, 1, k);
                    cells.Add((100 * Math.Min(Apart(p, head), Apart(p, feet)) + Apart(p, door), p));
                }
            cells.Sort((a, b) => a.cost.CompareTo(b.cost));
            foreach (var (_, p) in cells)
                foreach (double up in new[] { 0.001, 0.07, 0.13 })   // a carpet may lie there
                {
                    var at = new Vec3d(p.X + 0.5, p.InternalY + up, p.Z + 0.5);
                    if (who.World.CollisionTester.IsColliding(ba, who.SelectionBox, at, false)) continue;
                    at.Y = p.Y + up;
                    return at;
                }
            return null;
        }

        /// <summary>The trailer in whose room a block stands: its floor is one or two blocks below.</summary>
        static bool SiteAround(IBlockAccessor ba, BlockPos pos, out TravelSite site)
        {
            for (int d = 1; d <= 2; d++)
                if (ba.GetBlockEntity(pos.DownCopy(d)) is BlockEntityTravelShell be && be.J == 0 && TravelSite.Inside(be.I, d, be.K)) { site = be.Site; return true; }
            site = default;
            return false;
        }
    }
}
