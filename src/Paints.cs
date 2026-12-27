using System;
using System.Collections.Generic;
using System.Linq;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.Common;

namespace DirtBike
{
    /// <summary>
    /// The paints of a vehicle that differ in their colours only share one image: the zip holds the sheet in the first of them and, in
    /// config/paints/&lt;vehicle&gt;.json, the 256 colours of each of the others (tools/vkit/png.py, save_paints). The other sheets are made
    /// from those when the game asks for them, by putting the other colours into the first PNG. With a dozen looks per vehicle that
    /// is what keeps the download well below the ModDB's limit.
    ///
    /// A sheet that is there as a file (a mod folder with everything in it, a texture pack) is left alone.
    /// </summary>
    public sealed class Paints : IAssetOrigin
    {
        const string Domain = "modernvehicles";
        readonly IAssetManager assets;
        readonly Dictionary<AssetLocation, (AssetLocation of, byte[] colours)> made = new Dictionary<AssetLocation, (AssetLocation, byte[])>();

        public string OriginPath => "modernvehicles-paints";

        Paints(IAssetManager assets) { this.assets = assets; }

        /// <summary>Client, before any texture is loaded.</summary>
        public static void Register(ICoreClientAPI capi)
        {
            var origin = new Paints(capi.Assets);
            foreach (IAsset table in capi.Assets.GetMany("config/paints/", Domain))
            {
                try
                {
                    var t = table.ToObject<Dictionary<string, string>>();
                    string name = System.IO.Path.GetFileNameWithoutExtension(table.Name);
                    AssetLocation At(string paint) => new AssetLocation(Domain, "textures/entity/vehicle/" + name + "-paint-" + paint + ".png");
                    AssetLocation of = At(t["of"]);
                    foreach (var (paint, colours) in t.Where(e => e.Key != "of"))
                    {
                        AssetLocation at = At(paint);
                        if (capi.Assets.Exists(at)) continue;
                        origin.made[at] = (of, Convert.FromBase64String(colours));
                        capi.Assets.Add(at, new Asset(null, at, origin));
                    }
                }
                catch (Exception e)
                {
                    capi.Logger.Error("[modernvehicles] The paints in {0} cannot be used: {1}", table.Location, e.Message);
                }
            }
        }

        public void LoadAsset(IAsset asset)
        {
            if (!TryLoadAsset(asset)) throw new Exception("No paint for " + asset.Location);
        }

        public bool TryLoadAsset(IAsset asset)
        {
            if (!made.TryGetValue(asset.Location, out var m)) return false;
            byte[] png = assets.TryGet(m.of)?.Data;
            if (png == null) return false;
            asset.Data = Repaint(png, m.colours);
            asset.Origin = this;
            return true;
        }

        /// <summary>The same PNG with another palette.</summary>
        public static byte[] Repaint(byte[] png, byte[] colours)
        {
            // signature, then chunks: length, type, data, checksum
            for (int at = 8; at + 12 <= png.Length;)
            {
                int length = png[at] << 24 | png[at + 1] << 16 | png[at + 2] << 8 | png[at + 3];
                if (png[at + 4] == 'P' && png[at + 5] == 'L' && png[at + 6] == 'T' && png[at + 7] == 'E')
                {
                    var made = (byte[])png.Clone();
                    Array.Copy(colours, 0, made, at + 8, Math.Min(length, colours.Length));
                    uint crc = 0xFFFFFFFF;
                    for (int i = at + 4; i < at + 8 + length; i++)
                    {
                        crc ^= made[i];
                        for (int k = 0; k < 8; k++) crc = (crc & 1) != 0 ? crc >> 1 ^ 0xEDB88320 : crc >> 1;
                    }
                    crc = ~crc;
                    for (int k = 0; k < 4; k++) made[at + 8 + length + k] = (byte)(crc >> (24 - 8 * k));
                    return made;
                }
                at += 12 + length;
            }
            throw new Exception("a sheet without a palette");
        }

        public List<IAsset> GetAssets(AssetCategory category, bool shouldLoad = true) => new List<IAsset>();
        public List<IAsset> GetAssets(AssetLocation baseLocation, bool shouldLoad = true) => new List<IAsset>();
        public bool IsAllowedToAffectGameplay() => false;
    }
}
