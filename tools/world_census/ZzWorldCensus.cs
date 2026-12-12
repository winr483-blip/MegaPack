// Dev tool, not part of the pack: after world generation writes <save dir>\census.txt
// with modded biome tiles (count, x ranges, depth) and a surface strip of the whole world.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using Terraria;
using Terraria.ID;
using Terraria.ModLoader;

namespace ZzWorldCensus
{
    public class ZzWorldCensus : Mod { }

    public class CensusSystem : ModSystem
    {
        private const int Bin = 25;
        private const int MinPerBin = 30;
        private const int Strip = 100;

        private sealed class Group
        {
            public long Count;
            public int MinY = int.MaxValue, MaxY;
            public readonly SortedDictionary<int, int> Bins = new();
            public readonly Dictionary<string, int> Names = new();
        }

        // Test-only workaround: on a dedicated server Thorium's bird feeder hook reads ModPlayer of a
        // player that has none and world generation dies (seen via SOTS and FargoSouls passes).
        // Our hook is added last, so it answers before Thorium's runs. WorldGen.gen and
        // generatingWorld are false in those passes, so the test is "server without players".
        public override void PostSetupContent()
        {
            On_WorldGen.KillTile_ShouldDropSeeds += NoSeedsDuringWorldGen;
        }

        private static bool NoSeedsDuringWorldGen(On_WorldGen.orig_KillTile_ShouldDropSeeds orig, int x, int y)
            => !(Main.netMode == NetmodeID.Server && !Main.player.Any(p => p != null && p.active)) && orig(x, y);

        public override void PostWorldGen()
        {
            try { Write(); }
            catch (Exception e) { Mod.Logger.Error("census failed: " + e); }
        }

        private static string TileName(int type)
        {
            ModTile mod = TileLoader.GetTile(type);
            return mod != null ? mod.Mod.Name + "/" + mod.Name : TileID.Search.GetName(type);
        }

        private static string GroupKey(int type)
        {
            ModTile mod = TileLoader.GetTile(type);
            if (mod == null)
                return null;
            string name = mod.Name;
            if (mod.Mod.Name == "CalamityMod")
            {
                if (name.Contains("Sulphur")) return "Calamity:SulphurousSea";
                string ns = mod.GetType().Namespace ?? "";
                if (ns.EndsWith("SunkenSea")) return "Calamity:SunkenSea";
                if (ns.EndsWith("Abyss")) return "Calamity:Abyss";
                if (ns.EndsWith("Astral")) return "Calamity:Astral";
                return null;
            }
            if (mod.Mod.Name == "SpiritReforged")
            {
                string[] parts = (mod.GetType().Namespace ?? "").Split('.');
                return "Spirit:" + (parts.Length > 2 ? parts[2] : "other");
            }
            return "mod:" + mod.Mod.Name;
        }

        private void Write()
        {
            var text = new StringBuilder();
            text.AppendLine($"world {Main.maxTilesX}x{Main.maxTilesY} seed={Main.ActiveWorldFileData?.SeedText} crimson={WorldGen.crimson} dungeonX={Main.dungeonX} surface={(int)Main.worldSurface} rock={(int)Main.rockLayer}");

            var groups = new SortedDictionary<string, Group>();
            var keys = new Dictionary<int, string>();
            for (int x = 0; x < Main.maxTilesX; x++)
            {
                for (int y = 0; y < Main.maxTilesY; y++)
                {
                    Tile tile = Main.tile[x, y];
                    if (!tile.HasTile || tile.TileType < TileID.Count)
                        continue;
                    int type = tile.TileType;
                    if (!keys.TryGetValue(type, out string key))
                        keys[type] = key = GroupKey(type);
                    if (key == null)
                        continue;
                    if (!groups.TryGetValue(key, out Group g))
                        groups[key] = g = new Group();
                    g.Count++;
                    g.MinY = Math.Min(g.MinY, y);
                    g.MaxY = Math.Max(g.MaxY, y);
                    g.Bins[x / Bin] = g.Bins.GetValueOrDefault(x / Bin) + 1;
                    string n = TileName(type);
                    g.Names[n] = g.Names.GetValueOrDefault(n) + 1;
                }
            }

            text.AppendLine("== groups: count, depth, x ranges (25-tile bins with >=30 tiles)");
            foreach (var (key, g) in groups)
            {
                var ranges = new List<(int from, int to)>();
                foreach (var (bin, count) in g.Bins)
                {
                    if (count < MinPerBin)
                        continue;
                    if (ranges.Count > 0 && ranges[^1].to >= bin * Bin - Bin)
                        ranges[^1] = (ranges[^1].from, (bin + 1) * Bin);
                    else
                        ranges.Add((bin * Bin, (bin + 1) * Bin));
                }
                bool detail = !key.StartsWith("mod:");
                string shown = detail ? string.Join(" ", ranges.Take(16).Select(r => $"{r.from}-{r.to}")) : $"{ranges.Count} ranges";
                string top = detail ? " | " + string.Join(", ", g.Names.OrderByDescending(p => p.Value).Take(4).Select(p => $"{p.Key.Split('/')[1]}={p.Value}")) : "";
                text.AppendLine($"{key}: {g.Count} y={g.MinY}-{g.MaxY} x: {shown}{top}");
            }

            AppendSpiritOceans(text);

            text.AppendLine("== surface strip (100 columns): top solid tiles, water columns");
            int top0 = (int)(Main.worldSurface * 0.35);
            int bottom = Math.Min(Main.maxTilesY - 1, (int)Main.worldSurface + 200);
            for (int start = 0; start < Main.maxTilesX; start += Strip)
            {
                var names = new Dictionary<string, int>();
                int water = 0, columns = 0;
                for (int x = start; x < Math.Min(start + Strip, Main.maxTilesX); x++)
                {
                    columns++;
                    bool wet = false;
                    for (int y = top0; y < bottom; y++)
                    {
                        Tile tile = Main.tile[x, y];
                        if (tile.LiquidAmount > 0 && tile.LiquidType == LiquidID.Water)
                            wet = true;
                        if (tile.HasTile && Main.tileSolid[tile.TileType])
                        {
                            string n = TileName(tile.TileType);
                            names[n] = names.GetValueOrDefault(n) + 1;
                            break;
                        }
                    }
                    if (wet)
                        water++;
                }
                string list = string.Join(", ", names.OrderByDescending(p => p.Value).Take(3).Select(p => $"{p.Key} {p.Value * 100 / columns}%"));
                text.AppendLine($"{start}: {list}{(water > 0 ? $" | water {water * 100 / columns}%" : "")}");
            }

            string path = Path.Combine(Main.SavePath, "census.txt");
            File.WriteAllText(path, text.ToString());
            Mod.Logger.Info("census written: " + path);
        }

        private static void AppendSpiritOceans(StringBuilder text)
        {
            if (!ModLoader.TryGetMod("SpiritReforged", out Mod spirit))
                return;
            Type type = spirit.Code.GetType("SpiritReforged.Content.Ocean.OceanGeneration");
            const BindingFlags all = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static;
            foreach (string name in new[] { "LeftOcean", "RightOcean", "Shape" })
            {
                object value = type?.GetField(name, all)?.GetValue(null) ?? type?.GetProperty(name, all)?.GetValue(null);
                text.AppendLine($"spirit {name} = {value ?? "?"}");
            }
        }
    }
}
