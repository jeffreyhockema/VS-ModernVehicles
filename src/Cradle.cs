using System;
using DirtBike.Sim;
using ProtoBuf;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Config;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace DirtBike
{
    /// <summary>What makes a vehicle a boat for everything around the ride model (which has its own values, SimTuning.Hull*).</summary>
    public sealed class BoatSpec
    {
        /// <summary>Where the bow throws its spray: blocks ahead of the middle, one or more places along each side.</summary>
        public float[] Lines = { 1.5f };
        /// <summary>The propeller or the jet nozzle, model pixels.</summary>
        public float PropX = 24, PropY, PropZ = 8;
        /// <summary>Times the ordinary spray, and the size of the plume a jet throws up behind it (0 = none).</summary>
        public float Spray = 1, Rooster;

        public static BoatSpec Read(JsonObject c)
        {
            if (c == null || !c.Exists) return null;
            var s = new BoatSpec();
            s.Lines = c["lines"].AsArray<float>(s.Lines);
            s.PropX = c["prop"]["x"].AsFloat(s.PropX); s.PropY = c["prop"]["y"].AsFloat(s.PropY); s.PropZ = c["prop"]["z"].AsFloat(s.PropZ);
            s.Spray = c["spray"].AsFloat(s.Spray); s.Rooster = c["rooster"].AsFloat(0);
            return s;
        }
    }

    /// <summary>The place for a boat on a trailer: which one fits, and where the origin of its model lies (model pixels of the trailer).</summary>
    public sealed class CradleSpec
    {
        public string Fits;
        public float Fwd, Up;

        public static CradleSpec Read(JsonObject c)
        {
            if (c == null || !c.Exists) return null;
            return new CradleSpec { Fits = c["fits"].AsString(""), Fwd = (8 - c["x"].AsFloat(8)) / 16f, Up = c["y"].AsFloat(8) / 16f };
        }

        public bool Takes(Entity boat) => boat is EntityDirtBike v && v.Profile.Boat != null && v.Code.FirstCodePart() == Fits;
    }

    /// <summary>Driver's client to the server: the boat leaves its trailer (it reverses, or the key was pressed).</summary>
    [ProtoContract]
    public class LaunchMsg
    {
        [ProtoMember(1)] public long BoatId;
    }

    /// <summary>
    /// Boats on their trailers. As with a trailer on the ball, all that is kept is one number on the one that is carried: the entity id of
    /// the trailer (a watched attribute). From there every side puts the boat onto its own copy of the trailer, the server in the trailer's
    /// tick, a client once per frame, so the two are one body for everybody.
    ///
    /// Launching goes as in real life: the trailer is backed into the water until the boat floats, somebody gets in and reverses. Coming
    /// back, the boat is driven up between the guides and is held as soon as it lies over its place. The hitch key, and a click on the
    /// trailer, do the same for a boat that lies near it.
    /// </summary>
    public static class Cradle
    {
        public const string CarrierKey = "morvCradle";
        /// <summary>So far from its place a boat may be for the key or a click (blocks), and for being caught on the way in.</summary>
        public const double Reach = 4.5, Catch = 1.0;
        const double Sight = 12;

        /// <summary>World position (Y without the dimension) of the place for the boat's origin.</summary>
        public static void Place(EntityTrailer trailer, BikePose pose, out double x, out double y, out double z)
        {
            CradleSpec c = trailer.Profile.Cradle;
            pose.BodyPoint(-c.Fwd, c.Up, 0, out x, out y, out z);
        }

        /// <summary>Lays the pose of a boat onto the trailer's: the same rotation, its origin at the cradle.</summary>
        public static void Lay(EntityTrailer trailer, BikePose on, BikePose boat, SimTuning arms)
        {
            Place(trailer, on, out double x, out double y, out double z);
            boat.FromEntity(x, y, z, on.Yaw, on.BodyPitch, on.Lean, 0, arms.WheelFront, arms.WheelRear);
            // pitch and lean turn about a point above the origin
            boat.BodyPoint(0, 0, 0, out double bx, out double by, out double bz);
            boat.X += x - bx; boat.BaseY += y - by; boat.Z += z - bz; boat.SeatY += y - by;
            boat.WheelFrontY += y - by; boat.WheelRearY += y - by;
        }

        // ================================================================== water

        /// <summary>Height of the water over or just under this point; NaN = none.</summary>
        public static double WaterAt(IBlockAccessor ba, BlockPos p, int dimension, double x, double y, double z)
        {
            p.SetDimension(dimension);
            p.Set((int)Math.Floor(x), (int)Math.Floor(y) - 1, (int)Math.Floor(z));
            double top = double.NaN;
            for (int i = 0; i < 6; i++, p.Y++)
            {
                Block f = ba.GetBlock(p, BlockLayersAccess.Fluid);
                if (f == null || f.Id == 0 || !f.IsLiquid()) { if (!double.IsNaN(top)) break; continue; }
                top = p.Y + Math.Max(1, f.LiquidLevel) / 8.0;
            }
            return top;
        }

        /// <summary>The boat lies so deep in the water that it would float: under its middle and under its stern.</summary>
        public static bool Floats(EntityDirtBike boat, BikePose at = null)
        {
            SimTuning t = boat.Physics?.Tuning;
            if (t == null) return false;
            at ??= boat.Pose;
            var p = new BlockPos(boat.Pos.Dimension);
            IBlockAccessor ba = boat.World.BlockAccessor;
            for (int i = 0; i < 2; i++)
            {
                at.BodyPoint(i == 0 ? 0 : -t.TailOffset - 0.3f, 0, 0, out double x, out double y, out double z);
                double w = WaterAt(ba, p, boat.Pos.Dimension, x, y, z);
                if (double.IsNaN(w) || w - y < 0.6 * t.HullDraft) return false;
            }
            return true;
        }

        // ================================================================== server

        /// <summary>Puts the boat on the trailer.</summary>
        public static void Load(EntityTrailer trailer, EntityDirtBike boat)
        {
            boat.WatchedAttributes.SetLong(CarrierKey, trailer.EntityId);
            trailer.Hold(boat);
            trailer.MarkModified();
            boat.World.BlockAccessor.GetChunkAtBlockPos(boat.Pos.AsBlockPos)?.MarkModified();
            boat.World.PlaySoundAt(new AssetLocation("game:sounds/effect/latch"), boat, null, true, 16, 0.8f);
        }

        /// <summary>Lets it go. It is left where it is: floating, or it settles beside or on the trailer's place.</summary>
        public static void Release(EntityDirtBike boat)
        {
            if (boat.CarrierId == 0) return;
            EntityTrailer from = boat.Carrier;
            boat.WatchedAttributes.SetLong(CarrierKey, 0);
            from?.LetBoatGo();
            // off the ground as far as whoever simulates it now is concerned: it comes up or down by itself
            boat.Pos.Motion.Set(0, -1e-6, 0);
            boat.Physics?.ResetSimulationState();
            boat.Physics?.Wake();
            boat.World.BlockAccessor.GetChunkAtBlockPos(boat.Pos.AsBlockPos)?.MarkModified();
        }

        /// <summary>The trailer's look for a boat that is driven onto it. True: one was taken.</summary>
        internal static bool CatchBoat(EntityTrailer trailer, ref bool letGo)
        {
            CradleSpec c = trailer.Profile.Cradle;
            BikePose pose = trailer.Pose;
            Place(trailer, pose, out double x, out double y, out double z);
            bool near = false;
            foreach (Entity e in trailer.World.GetEntitiesAround(trailer.Pos.XYZ, 6, 4, c.Takes))
            {
                var v = (EntityDirtBike)e;
                if (!v.Alive || v.CarrierId != 0 || v.Pos.Dimension != trailer.Pos.Dimension) continue;
                double d = TowHitch.Across(v.Pos.X, v.Pos.Z, x, z);
                near |= d < 2.5;
                if (letGo || d > Catch || v.Rider == null || Math.Abs(v.Pos.Y - y) > 1.3) continue;
                if (Math.Abs(Math.IEEERemainder(v.Pos.Yaw - pose.Yaw, 2 * Math.PI)) > 0.6) continue;
                Vec3d m = v.Pos.Motion;
                double forward = (m.X * Math.Sin(v.Pos.Yaw) + m.Z * Math.Cos(v.Pos.Yaw)) * 60;
                if (forward < -0.2 || forward > 12) continue;
                if (v.Rider is EntityPlayer ep && trailer.World.PlayerByUid(ep.PlayerUID) is IPlayer plr && !VehicleAccess.Allowed(trailer, plr, EnumBlockAccessFlags.Use)) { letGo = true; return false; }
                Load(trailer, v);
                return true;
            }
            if (!near) letGo = false;
            return false;
        }

        /// <summary>The boat nearest to the trailer's place that fits, within <see cref="Reach"/>.</summary>
        public static EntityDirtBike BoatNear(EntityTrailer trailer)
        {
            CradleSpec c = trailer.Profile.Cradle;
            if (c == null || trailer.Boat != null) return null;
            Place(trailer, trailer.Pose, out double x, out double y, out double z);
            EntityDirtBike best = null; double at = Reach;
            foreach (Entity e in trailer.World.GetEntitiesAround(trailer.Pos.XYZ, 8, 4, c.Takes))
            {
                var v = (EntityDirtBike)e;
                double d = TowHitch.Across(v.Pos.X, v.Pos.Z, x, z);
                if (!v.Alive || v.CarrierId != 0 || v.Pos.Dimension != trailer.Pos.Dimension || Math.Abs(v.Pos.Y - y) > 2.5 || d >= at) continue;
                best = v; at = d;
            }
            return best;
        }

        /// <summary>The empty trailer whose place is nearest to the boat.</summary>
        public static EntityTrailer TrailerNear(EntityDirtBike boat, double reach, out double distance)
        {
            EntityTrailer best = null; distance = reach;
            foreach (Entity e in boat.World.GetEntitiesAround(boat.Pos.XYZ, (float)reach + 4, 5, e => e is EntityTrailer t && t.Profile.Cradle != null))
            {
                var t = (EntityTrailer)e;
                if (!t.Alive || !t.Profile.Cradle.Takes(boat) || t.Boat != null || t.Pos.Dimension != boat.Pos.Dimension) continue;
                Place(t, t.Pose, out double x, out double y, out double z);
                double d = TowHitch.Across(boat.Pos.X, boat.Pos.Z, x, z);
                if (d >= distance || Math.Abs(boat.Pos.Y - y) > 2.5) continue;
                best = t; distance = d;
            }
            return best;
        }

        /// <summary>Server: somebody wants this boat on that trailer (a click on the trailer, or the key in the boat). False and a message when it cannot be.</summary>
        public static bool TryLoad(EntityTrailer trailer, EntityDirtBike boat, EntityAgent by)
        {
            if (by is EntityPlayer ep)
            {
                IPlayer plr = trailer.World.PlayerByUid(ep.PlayerUID);
                if (plr == null || !VehicleAccess.Allowed(trailer, plr, EnumBlockAccessFlags.Use) || !VehicleAccess.Allowed(boat, plr, EnumBlockAccessFlags.Use)) return false;
            }
            if (EntityTrailer.TooFast(boat) || trailer.Tow is EntityDirtBike tow && EntityTrailer.TooFast(tow)) { VehiclePickup.Error(by, "boat", "modernvehicles:hitch-moving"); return false; }
            Load(trailer, boat);
            return true;
        }

        /// <summary>Server: the hitch key in the driver's seat of a boat.</summary>
        public static void Key(EntityDirtBike boat, EntityPlayer driver)
        {
            if (boat.CarrierId != 0) { Launch(boat, driver, true); return; }
            EntityTrailer t = TrailerNear(boat, Reach, out _);
            if (t == null) VehiclePickup.Error(driver, "boat", "modernvehicles:boat-notrailer");
            else TryLoad(t, boat, driver);
        }

        /// <summary>Server: off the trailer, if there is water enough under it.</summary>
        static void Launch(EntityDirtBike boat, EntityPlayer driver, bool tell)
        {
            if (boat.Carrier?.Tow is EntityDirtBike tow && EntityTrailer.TooFast(tow)) { if (tell) VehiclePickup.Error(driver, "boat", "modernvehicles:hitch-moving"); return; }
            if (!Floats(boat)) { if (tell) VehiclePickup.Error(driver, "boat", "modernvehicles:boat-nowater"); return; }
            Release(boat);
        }

        public static void OnLaunch(ICoreServerAPI api, IServerPlayer from, LaunchMsg msg)
        {
            EntityPlayer driver = from?.Entity;
            if (msg == null || driver?.MountedOn == null || !driver.MountedOn.CanControl || driver.MountedOn.Entity is not EntityDirtBike v || v.EntityId != msg.BoatId || v.CarrierId == 0) return;
            Launch(v, driver, false);
        }

        // ================================================================== client

        /// <summary>The line on the screen for whoever drives a boat, or a vehicle with a boat on its trailer.</summary>
        public static string Hint(ICoreClientAPI capi, EntityDirtBike v)
        {
            string key = capi.Input.GetHotKeyByCode(TowHitch.HotkeyCode)?.CurrentMapping?.ToString() ?? "U";
            if (v.Profile.Boat == null)
                return v.Towed?.Boat is EntityDirtBike b && Math.Abs(v.Physics?.Speed ?? 0) < 3 && Floats(b) ? Lang.Get("modernvehicles:hud-boatfloats") : null;
            if (v.CarrierId != 0) return Lang.Get(Floats(v) ? "modernvehicles:hud-launch" : "modernvehicles:hud-boatdry");
            if (Math.Abs(v.Physics?.Speed ?? 0) > 9) return null;
            EntityTrailer t = TrailerNear(v, Sight, out double d);
            return t == null ? null : d > Reach ? Lang.Get("modernvehicles:hud-boattrailer", d.ToString("0.0")) : Lang.Get("modernvehicles:hud-boatload", d.ToString("0.0"), key);
        }
    }
}
