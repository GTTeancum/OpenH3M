// partprobe <360 map> [sbsp name filter]: tallies of every structure BSP mesh's flags, vertex types and part type/flag
// fields as TagTool reads them, to compare a converted map's level geometry with a stock map's (read only).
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
    static class PartProbe
    {
        public static int Run(string[] a)
        {
            var c = GameCache.Open(new FileInfo(a[1]));
            using var s = c.OpenCacheRead();
            foreach (var t in c.TagCache.NonNull().Where(t => t.IsInGroup("sbsp") && (a.Length < 3 || t.Name.Contains(a[2]))))
            {
                ScenarioStructureBsp b; try { b = c.Deserialize<ScenarioStructureBsp>(s, t); } catch (Exception e) { Console.WriteLine($"{t.Name}: {e.Message}"); continue; }
                var meshes = b.Geometry?.Meshes; if (meshes == null || meshes.Count == 0) { Console.WriteLine($"== {t.Name}: no meshes"); continue; }
                Console.WriteLine($"== {t.Name}: {meshes.Count} meshes, {meshes.Sum(m => m.Parts.Count)} parts, clusters {b.Clusters?.Count}, instances {b.InstancedGeometryInstances?.Count}");
                Tally("mesh", meshes.Cast<object>());
                Tally("part", meshes.SelectMany(m => m.Parts).Cast<object>());
                Tally("subpart", meshes.SelectMany(m => m.SubParts ?? new()).Cast<object>(), true);
            }
            return 0;
        }
        static void Tally(string what, IEnumerable<object> items, bool countOnly = false)
        {
            var list = items.ToList(); if (list.Count == 0) { Console.WriteLine($"  {what}: none"); return; }
            if (countOnly) { Console.WriteLine($"  {what}: {list.Count}"); return; }
            foreach (var f in list[0].GetType().GetFields(BindingFlags.Public | BindingFlags.Instance))
            {
                var ft = f.FieldType; if (!(ft.IsEnum || ft == typeof(byte) || ft == typeof(sbyte) || ft == typeof(bool))) continue;
                var g = list.GroupBy(o => f.GetValue(o)?.ToString() ?? "null").OrderByDescending(x => x.Count()).Take(8).Select(x => $"{x.Key} x{x.Count()}");
                Console.WriteLine($"  {what}.{f.Name}: {string.Join("; ", g)}");
            }
        }
    }
}
