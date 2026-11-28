// HO2H3_KEEP_BSPS="<index,...>": convert only these structure BSPs of the scenario (user 2026-11-28, Reflection: Reach's
// outer city BSPs 000 and 001 are replaced by a cheap sky; loading them cost split-screen budget and their backdrop
// caused the window glare). Every per-BSP list of the scenario is cut to the kept BSPs in the same order and every BSP
// mask / BSP index is renumbered:
//   structure BSPs; sky "active BSPs"; zone set BSP masks; zone set PVS: BSP mask, checksums, per-BSP PVS and, inside
//   each kept BSP's PVS, each cluster's per-BSP bit vectors and the cluster references; portal device mappings;
//   audibility cluster-to-room tables (bsp-major, sliced by each BSP's cluster count); scenario cluster data; the
//   lightmap's per-BSP entries (Lightmaps.cs); placed objects' origin BSP index.
// A setting a stock map would never hold (a reference to a dropped BSP) becomes -1 / is removed; each step is logged.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using TagTool.Tags.Definitions;

namespace Ho2H3
{
    public static class DropBsps
    {
        public static int[] Keep
        {
            get
            {
                var v = Environment.GetEnvironmentVariable("HO2H3_KEEP_BSPS");
                return string.IsNullOrEmpty(v) ? null : v.Split(',').Select(x => int.Parse(x.Trim())).ToArray();
            }
        }
        static int New(int old, int[] keep) => Array.IndexOf(keep, old);
        // a source BSP index -> its index in the converted scenario (unchanged without HO2H3_KEEP_BSPS; -1 if dropped)
        public static int Map(int old) { var k = Keep; return k == null ? old : Array.IndexOf(k, old); }
        static uint Mask(uint m, int[] keep)
        {
            uint r = 0; for (int i = 0; i < keep.Length; i++) if (((m >> keep[i]) & 1) != 0) r |= 1u << i; return r;
        }
        static List<T> Pick<T>(List<T> list, int[] keep, int expected, string what, List<string> log)
        {
            if (list == null) return null;
            if (list.Count != expected) { log.Add($"drop bsps: {what}: {list.Count} entries, expected {expected} (one per BSP); left as is"); return list; }
            return keep.Select(k => list[k]).ToList();
        }
        static void SetEnum(object o, string field, Func<uint, uint> f)
        {
            var fi = o.GetType().GetField(field); if (fi == null) return;
            var v = fi.GetValue(o); uint u = Convert.ToUInt32(Convert.ToInt64(v) & 0xFFFFFFFF);
            fi.SetValue(o, Enum.ToObject(fi.FieldType, f(u)));
        }

        // scn: the scenario as converted; clusterCounts: clusters of every source BSP in source order
        public static void Apply(Scenario scn, int[] clusterCounts, List<string> log)
        {
            var keep = Keep; if (keep == null) return;
            int nb = scn.StructureBsps?.Count ?? 0;
            if (keep.Any(k => k < 0 || k >= nb)) throw new Exception("HO2H3_KEEP_BSPS out of range");
            var names = string.Join(", ", keep.Select(k => scn.StructureBsps[k].StructureBsp?.Name));
            scn.StructureBsps = keep.Select(k => scn.StructureBsps[k]).ToList();
            foreach (var s in scn.SkyReferences ?? new()) SetEnum(s, "ActiveBsps", m => Mask(m, keep));
            foreach (var z in scn.ZoneSets ?? new()) SetEnum(z, "Bsps", m => Mask(m, keep));
            foreach (var zp in scn.ZoneSetPvs ?? new())
            {
                uint oldMask = Convert.ToUInt32(zp.StructureBspMask);
                var pvsOrder = Enumerable.Range(0, 32).Where(b => ((oldMask >> b) & 1) != 0).ToList();   // PVS rows are in mask order
                var keepRows = keep.Where(k => pvsOrder.Contains(k)).Select(k => pvsOrder.IndexOf(k)).ToArray();
                SetEnum(zp, "StructureBspMask", m => Mask(m, keep));
                zp.BspChecksums = Pick(zp.BspChecksums, keepRows, pvsOrder.Count, "pvs checksums", log);
                zp.StructureBspPvs = Pick(zp.StructureBspPvs, keepRows, pvsOrder.Count, "pvs per bsp", log);
                zp.PortaldeviceMapping = Pick(zp.PortaldeviceMapping, keepRows, pvsOrder.Count, "portal device mappings", log);
                foreach (var bp in zp.StructureBspPvs ?? new())
                {
                    foreach (var list in new[] { bp.ClusterPvs, bp.ClusterPvsDoorsClosed })
                        foreach (var c in list ?? new())
                            c.ClusterPvsBitVectors = Pick(c.ClusterPvsBitVectors, keepRows, pvsOrder.Count, "cluster pvs bit vectors", log);
                }
            }
            // audibility: cluster -> room tables run over every BSP's clusters in BSP order
            foreach (var a in scn.ZoneSetAudibility ?? new())
            {
                int total = clusterCounts.Sum();
                IList Slice(IList l)
                {
                    if (l == null || l.Count != total) return l;
                    var r = (IList)Activator.CreateInstance(l.GetType());
                    foreach (var k in keep) { int s = clusterCounts.Take(k).Sum(); for (int i = 0; i < clusterCounts[k]; i++) r.Add(l[s + i]); }
                    return r;
                }
                a.BspClusterToRoomBoundsMappings = (List<Scenario.ZoneSetAudibilityBlock.BspClusterToRoomBoundsMapping>)Slice(a.BspClusterToRoomBoundsMappings);
                a.BspClusterToRoomIndices = (List<Scenario.ZoneSetAudibilityBlock.BspClusterToRoomIndex>)Slice(a.BspClusterToRoomIndices);
            }
            scn.ScenarioClusterData = Pick(scn.ScenarioClusterData, keep, nb, "scenario cluster data", log);
            // every BSP index field anywhere in the scenario (object origins, cluster references, trigger volumes, ...):
            // old index -> kept position, a dropped BSP -> -1; cluster references to a dropped BSP are then removed
            int moved = 0, cleared = 0; var seen = new HashSet<object>(ReferenceEqualityComparer.Instance);
            void Walk(object o, int depth)
            {
                if (o == null || depth > 12 || o is string || o is TagTool.Cache.CachedTag || o.GetType().IsPrimitive || o.GetType().IsEnum || !seen.Add(o)) return;
                if (o is IList l) { foreach (var e in l) Walk(e, depth + 1); return; }
                if (!(o is TagTool.Tags.TagStructure)) return;
                foreach (var f in o.GetType().GetFields())
                {
                    if (f.Name == "BspIndex" || f.Name == "OriginBspIndex" || f.Name == "StructureBspIndex")
                    {
                        if (f.FieldType == typeof(short)) { short v = (short)f.GetValue(o); if (v >= 0) { int n = New(v, keep); f.SetValue(o, (short)n); if (n < 0) cleared++; else moved++; } }
                        else if (f.FieldType == typeof(sbyte)) { sbyte v = (sbyte)f.GetValue(o); if (v >= 0) { int n = New(v, keep); f.SetValue(o, (sbyte)n); if (n < 0) cleared++; else moved++; } }
                        continue;
                    }
                    Walk(f.GetValue(o), depth + 1);
                }
            }
            Walk(scn, 0);
            foreach (var zp in scn.ZoneSetPvs ?? new())
                foreach (var bp in zp.StructureBspPvs ?? new())
                    foreach (var cm in bp.ClusterMappings ?? new())
                        foreach (var refs in new[] { cm.RootClusters, cm.AttachedClusters, cm.ConnectedClusters, cm.Clusters })
                            refs?.RemoveAll(r => r.BspIndex < 0);
            log.Add($"drop bsps: kept {keep.Length} of {nb} structure BSPs ({names}); per-BSP lists cut, masks renumbered; BSP index fields: {moved} renumbered, {cleared} pointed at a dropped BSP (now -1)");
        }
    }
}
