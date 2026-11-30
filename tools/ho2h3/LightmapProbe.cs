// lmprobe <360 map | pak> [bsp index]: the scenario lightmap's per-BSP data as TagTool reads it (field values, block
// counts, the first entries of small blocks), to compare a converted map's lighting data with a stock Halo 3 map's.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using TagTool.Cache;
using TagTool.Tags.Definitions;

namespace Ho2H3
{
    static class LightmapProbe
    {
        static int ListShow = int.TryParse(Environment.GetEnvironmentVariable("LMPROBE_LIST"), out var n) ? n : 2;
        public static int Run(string[] a)
        {
            var c = a[1].EndsWith(".pak", StringComparison.OrdinalIgnoreCase) || a[1].EndsWith(".dat", StringComparison.OrdinalIgnoreCase) ? Program.OpenPak(a[1]) : GameCache.Open(new FileInfo(a[1]));
            using var s = c.OpenCacheRead();
            var scnTag = c.TagCache.NonNull().Where(t => t.IsInGroup("scnr")).Last();
            var scn = c.Deserialize<Scenario>(s, scnTag);
            var sldt = c.Deserialize<ScenarioLightmap>(s, scn.Lightmap);
            Console.WriteLine($"scenario {scnTag.Name}, lightmap {scn.Lightmap.Name}");
            Dump(sldt, "sldt", 0, 2);
            int only = a.Length > 2 ? int.Parse(a[2]) : -1;
            var list = sldt.Lightmaps ?? new System.Collections.Generic.List<ScenarioLightmapBspData>();
            if (sldt.PerPixelLightmapDataReferences != null)
                foreach (var r in sldt.PerPixelLightmapDataReferences)
                    if (r?.LightmapBspData != null) list.Add(c.Deserialize<ScenarioLightmapBspData>(s, r.LightmapBspData));
            for (int i = 0; i < list.Count; i++)
                if (only < 0 || only == i) Dump(list[i], $"lightmap[{i}]", 0, 3);
            // probe directionality: dominant light intensity against the SH constant term, per probe (luminance)
            void Stats(string what, IEnumerable<object> probes)
            {
                var r = new List<double>();
                foreach (var pr in probes)
                {
                    if (pr == null) continue;
                    double[] F(string n) => ((IEnumerable)pr.GetType().GetField(n).GetValue(pr)).Cast<object>().Select(v => v is short sh ? (double)BitConverter.Int16BitsToHalf(sh) : v is ushort us ? (double)BitConverter.UInt16BitsToHalf(us) : Convert.ToDouble(v)).ToArray();
                    var dir = F("DominantLightDirection"); var di = F("DominantLightIntensity");
                    var dc = (F("SHRed")[0] * .3 + F("SHGreen")[0] * .59 + F("SHBlue")[0] * .11);
                    var lin = new[] { 1, 2, 3 }.Select(k => F("SHRed")[k] * .3 + F("SHGreen")[k] * .59 + F("SHBlue")[k] * .11).ToArray();
                    double dl = di[0] * .3 + di[1] * .59 + di[2] * .11;
                    double ll = Math.Sqrt(lin.Sum(x => x * x));
                    if (dc > 0) r.Add(dl / dc);
                    if (r.Count <= 4) Console.WriteLine($"{what} probe: dir {string.Join(" ", dir.Select(x => x.ToString("F3")))} dominant {string.Join(" ", di.Select(x => x.ToString("F3")))} sh0 {dc:F3} |sh1| {ll:F3}");
                }
                r.Sort();
                if (r.Count > 0) Console.WriteLine($"{what}: {r.Count} probes, dominant/ambient median {r[r.Count / 2]:F3}, 90% {r[r.Count * 9 / 10]:F3}, max {r[^1]:F3}");
            }
            Stats("scenery", (sldt.SceneryLightProbes ?? new()).Select(p => (object)p.LightProbe));
            foreach (var l in list) Stats("instanced", (l.InstancedGeometryLightProbes ?? new()).Select(p => (object)p.LightProbe));
            return 0;
        }

        static void Dump(object o, string path, int depth, int maxDepth)
        {
            if (o == null) { Console.WriteLine($"{path} = null"); return; }
            var t = o.GetType();
            if (t.IsPrimitive || o is string || t.IsEnum || o is CachedTag || t.Namespace == "TagTool.Common" && !(o is IList) && o.ToString() != t.FullName)
            { Console.WriteLine($"{path} = {Fmt(o)}"); return; }
            if (o is IList l)
            {
                Console.WriteLine($"{path} [{l.Count}]");
                if (depth >= maxDepth) return;
                var et = l.Count > 0 ? l[0]?.GetType() : null;
                bool scalar = et != null && (et.IsPrimitive || et.IsEnum);
                if (scalar) { Console.WriteLine($"{path} = {string.Join(" ", l.Cast<object>().Take(24).Select(Fmt))}{(l.Count > 24 ? " ..." : "")}"); return; }
                for (int i = 0; i < Math.Min(l.Count, ListShow); i++) Dump(l[i], $"{path}[{i}]", depth + 1, maxDepth);
                return;
            }
            if (depth > maxDepth) { Console.WriteLine($"{path} = <{t.Name}>"); return; }
            foreach (var f in t.GetFields(BindingFlags.Public | BindingFlags.Instance))
            {
                if (f.Name == "Geometry" || f.FieldType.Name == "RenderGeometry") { Console.WriteLine($"{path}/{f.Name} = <geometry>"); continue; }
                Dump(f.GetValue(o), $"{path}/{f.Name}", depth + 1, maxDepth);
            }
        }

        static string Fmt(object o) => o switch
        {
            CachedTag ct => $"{ct.Group?.Tag} {ct.Name}",
            float f => f.ToString("G6"),
            _ => o.ToString()
        };
    }
}
