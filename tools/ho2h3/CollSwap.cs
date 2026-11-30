// Structure collision from a Halo 3 360 map built by the official H3EK tool (the "collision donor"), swapped into a
// converted structure BSP in place of the Halo Online collision and ramps (user 2026-11-28, Reflection: "staging the
// collision fixes in the good copy"). The donor is built from the same Reach source (tools\reflection-rebuild), so its
// world coordinates match.
//   swapprobe <360 map> [sbsp name filter]   collision inventory of every structure BSP: materials, instances, counts
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using TagTool.Cache;
using TagTool.Tags.Definitions;

namespace Ho2H3
{
    public static class CollSwap
    {
        // HO2H3_COLLISION_DONOR="<target sbsp name>|<donor 360 map>|<donor collision material list>": the donor map's only
        // structure BSP (names are not kept in it) supplies the collision; the list names its collision materials in block
        // order (from the H3EK tag, tool export-tag-to-xml), so they can be matched to the target's by shader file name.
        static string Spec(string name)
        {
            var v = Environment.GetEnvironmentVariable("HO2H3_COLLISION_DONOR"); if (string.IsNullOrEmpty(v)) return null;
            var p = v.Split('|'); return p.Length == 3 && p[0].Equals(name, StringComparison.OrdinalIgnoreCase) ? v : null;
        }
        static string Stem(string n) => n == null ? "" : n.Substring(n.LastIndexOfAny(new[] { '\\', '/' }) + 1).ToLowerInvariant();
        static string Key(string n)
        {
            n ??= ""; int k = n.IndexOf("__("); if (k >= 0) n = n.Substring(0, k);
            n = n.TrimStart('_', '%', '!', '?', '>', '*', '+', '-', '@', '#', '$', '^', '&', '~');
            n = System.Text.RegularExpressions.Regex.Replace(n, @"\.\d+$", ""); return n.TrimEnd('_').ToLowerInvariant();
        }
        static bool SameTransform(TagTool.Geometry.BspCollisionGeometry.InstancedGeometryInstance a, TagTool.Geometry.BspCollisionGeometry.InstancedGeometryInstance b, double pos = 0.02, double rot = 0.002)
        {
            var m = a.Matrix; var n = b.Matrix;
            if (Math.Abs(m.m41 - n.m41) > pos || Math.Abs(m.m42 - n.m42) > pos || Math.Abs(m.m43 - n.m43) > pos) return false;
            float[] x = { m.m11, m.m12, m.m13, m.m21, m.m22, m.m23, m.m31, m.m32, m.m33 }, y = { n.m11, n.m12, n.m13, n.m21, n.m22, n.m23, n.m31, n.m32, n.m33 };
            for (int i = 0; i < 9; i++) if (Math.Abs(x[i] - y[i]) > rot * Math.Max(1, Math.Abs(a.Scale))) return false;
            return Math.Abs(a.Scale - b.Scale) <= rot * Math.Max(1, Math.Abs(a.Scale));
        }

        // Replace the structure collision and the collision of every placed piece that matches a donor piece (same name, same
        // transform). Returns false when no donor is configured for this BSP (the converter then builds its ramps as before).
        public static bool Apply(GameCache target, ScenarioStructureBsp sbsp, TagTool.Tags.Resources.StructureBspTagResources rdef, string name, List<string> log)
        {
            var spec = Spec(name); if (spec == null) return false;
            var p = spec.Split('|');
            var donorCache = GameCache.Open(new FileInfo(p[1]));
            ScenarioStructureBsp dsb; TagTool.Tags.Resources.StructureBspTagResources dr;
            using (var s = donorCache.OpenCacheRead())
            {
                var tags = donorCache.TagCache.NonNull().Where(t => t.IsInGroup("sbsp")).ToList();
                if (tags.Count != 1) throw new Exception($"collision donor: expected one structure BSP in {p[1]}, found {tags.Count}");
                dsb = donorCache.Deserialize<ScenarioStructureBsp>(s, tags[0]);
                dr = donorCache.ResourceCache.GetStructureBspTagResources(dsb.CollisionBspResource);
            }
            var donorMats = File.ReadAllLines(p[2]).Select(l => Stem(l.Trim())).Where(l => l.Length > 0).ToList();
            if (donorMats.Count != dsb.CollisionMaterials.Count) throw new Exception($"collision donor: material list has {donorMats.Count} names, donor BSP {dsb.CollisionMaterials.Count}");

            // donor material -> target collision material: same shader file name; else the target collision material sharing the
            // most name words (glass, bamboo, metal ...), logged
            var tStems = sbsp.CollisionMaterials.Select(m => Stem(m.RenderMethod?.Name)).ToList();
            var map = new short[donorMats.Count]; var fuzzy = new List<string>();
            for (int i = 0; i < donorMats.Count; i++)
            {
                int j = tStems.IndexOf(donorMats[i]);
                if (j < 0)
                {
                    var words = donorMats[i].Split('_', StringSplitOptions.RemoveEmptyEntries).ToHashSet();
                    j = Enumerable.Range(0, tStems.Count).OrderByDescending(k => tStems[k].Split('_').Count(words.Contains)).ThenBy(k => k).First();
                    fuzzy.Add($"{donorMats[i]}->{tStems[j]}");
                }
                map[i] = (short)j;
            }
            log.Add($"collision donor: {name}: {donorMats.Count} donor materials, {donorMats.Count - fuzzy.Count} matched by shader name, {fuzzy.Count} by nearest name: {string.Join(", ", fuzzy)}");
            int remapped = 0;
            void Remap(TagTool.Geometry.BspCollisionGeometry.CollisionGeometry g)
            {
                if (g?.Surfaces == null) return;
                foreach (var sf in g.Surfaces) if (sf.MaterialIndex >= 0 && sf.MaterialIndex < map.Length) { sf.MaterialIndex = map[sf.MaterialIndex]; remapped++; }
            }

            // structure: the donor's collision BSP; each portal names its plane in the new plane list (found by value, else added)
            var oldStruct = rdef.CollisionBsps[0]; var neu = dr.CollisionBsps[0];
            Remap(neu);
            int found = 0, added = 0;
            if (sbsp.ClusterPortals != null)
                foreach (var portal in sbsp.ClusterPortals)
                {
                    int oi = (int)(portal.PlaneIndex & 0x7FFFFFFF); if (oi >= oldStruct.Planes.Count) continue;
                    var op = oldStruct.Planes[oi].Value; int ni = -1;
                    for (int k = 0; k < neu.Planes.Count && ni < 0; k++)
                    {
                        var q = neu.Planes[k].Value;
                        if (Math.Abs(q.I - op.I) < 1e-3 && Math.Abs(q.J - op.J) < 1e-3 && Math.Abs(q.K - op.K) < 1e-3 && Math.Abs(q.D - op.D) < 1e-2) ni = k;
                    }
                    if (ni < 0) { neu.Planes.Add(new TagTool.Geometry.BspCollisionGeometry.Plane { Value = op }); ni = neu.Planes.Count - 1; added++; } else found++;
                    portal.PlaneIndex = (portal.PlaneIndex & unchecked((int)0x80000000)) | ni;
                }
            log.Add($"collision donor: {name}: structure collision {oldStruct.Surfaces?.Count} -> {neu.Surfaces?.Count} surfaces (leaves {oldStruct.Leaves?.Count} -> {neu.Leaves?.Count}); portal planes {found} found, {added} added");
            rdef.CollisionBsps[0] = neu;

            // placed pieces: each target definition whose every collidable instance matches a donor instance of one donor
            // definition with the same transform takes that definition's collision (same local space)
            var tInst = sbsp.InstancedGeometryInstances ?? new(); var dInst = dsb.InstancedGeometryInstances ?? new();
            var dByKey = Enumerable.Range(0, dInst.Count).GroupBy(i => Key(donorCache.StringTable.GetString(dInst[i].Name))).ToDictionary(g => g.Key, g => g.ToList());
            int swapped = 0, kept = 0, unmatched = 0, emptyDonor = 0; var usedDonor = new HashSet<int>();
            foreach (var g in Enumerable.Range(0, tInst.Count).GroupBy(i => (int)tInst[i].DefinitionIndex))
            {
                int td = g.Key; if (td < 0 || td >= rdef.InstancedGeometry.Count) continue;
                var tdef = rdef.InstancedGeometry[td];
                int dd = -2; bool ok = true;
                foreach (var ti in g)
                {
                    var k = Key(target.StringTable.GetString(tInst[ti].Name)); int hit = -1;
                    if (dByKey.TryGetValue(k, out var cands)) hit = cands.FirstOrDefault(di => SameTransform(tInst[ti], dInst[di]), -1);
                    if (hit < 0) { ok = false; break; }
                    usedDonor.Add(hit);
                    int d = dInst[hit].DefinitionIndex; if (dd == -2) dd = d; else if (dd != d) { ok = false; break; }
                }
                bool tHas = tdef.CollisionInfo?.Surfaces?.Count > 0;
                if (!ok || dd < 0 || dd >= dr.InstancedGeometry.Count) { if (tHas) unmatched++; continue; }
                var ddef = dr.InstancedGeometry[dd];
                bool dHas = ddef.CollisionInfo?.Surfaces?.Count > 0;
                if (!dHas) { if (tHas) emptyDonor++; continue; }   // the tool built none for it: the target's is kept (logged)
                Remap(ddef.CollisionInfo);
                tdef.CollisionInfo = ddef.CollisionInfo;
                tdef.BreakableSurfaces = ddef.BreakableSurfaces;
                // surface -> render triangle maps point into the donor's own meshes: left empty, as the converted structure has them
                tdef.SurfacePlanes?.Clear(); tdef.Planes?.Clear();
                swapped++; if (!tHas) kept++;
            }
            int donorColl = Enumerable.Range(0, dInst.Count).Count(i => dInst[i].DefinitionIndex >= 0 && dr.InstancedGeometry[dInst[i].DefinitionIndex].CollisionInfo?.Surfaces?.Count > 0);
            int donorCollUnused = Enumerable.Range(0, dInst.Count).Count(i => !usedDonor.Contains(i) && dInst[i].DefinitionIndex >= 0 && dr.InstancedGeometry[dInst[i].DefinitionIndex].CollisionInfo?.Surfaces?.Count > 0);
            log.Add($"collision donor: {name}: {swapped} piece definitions take the donor's collision ({kept} had none before); {unmatched} collidable definitions without a matching donor piece kept as converted; {emptyDonor} kept because the donor piece has no collision; donor collidable instances with no target piece: {donorCollUnused} of {donorColl}; {remapped} surfaces' materials remapped");
            return true;
        }
        // rayh <360 map> <sbsp filter> x y z dx dy dz: the structure collision surface a ray hits first, with its collision
        // material (shader) and surface flags; brute force over every surface (read-only)
        public static int RayH(string[] a)
        {
            var cache = GameCache.Open(new FileInfo(a[1]));
            using var s = cache.OpenCacheRead();
            var t = cache.TagCache.NonNull().First(x => x.IsInGroup("sbsp") && x.Name.Contains(a[2], StringComparison.OrdinalIgnoreCase));
            var bsp = cache.Deserialize<ScenarioStructureBsp>(s, t);
            var g = cache.ResourceCache.GetStructureBspTagResources(bsp.CollisionBspResource).CollisionBsps[0];
            var ic = System.Globalization.CultureInfo.InvariantCulture;
            double[] o = { double.Parse(a[3], ic), double.Parse(a[4], ic), double.Parse(a[5], ic) }, d = { double.Parse(a[6], ic), double.Parse(a[7], ic), double.Parse(a[8], ic) };
            double best = 1e9; int bs = -1;
            for (int si = 0; si < g.Surfaces.Count; si++)
            {
                var loop = new List<double[]>(); int e = g.Surfaces[si].FirstEdge, guard = 0;
                do
                {
                    var ed = g.Edges[e];
                    if (ed.RightSurface == si) { var p = g.Vertices[ed.EndVertex].Point; loop.Add(new double[] { p.X, p.Y, p.Z }); e = ed.ReverseEdge; }
                    else { var p = g.Vertices[ed.StartVertex].Point; loop.Add(new double[] { p.X, p.Y, p.Z }); e = ed.ForwardEdge; }
                } while (e != g.Surfaces[si].FirstEdge && guard++ < 64);
                for (int k = 1; k + 1 < loop.Count; k++)
                {
                    var v0 = loop[0]; var v1 = loop[k]; var v2 = loop[k + 1];
                    double[] e1 = { v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2] }, e2 = { v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2] };
                    double[] pv = { d[1] * e2[2] - d[2] * e2[1], d[2] * e2[0] - d[0] * e2[2], d[0] * e2[1] - d[1] * e2[0] };
                    double det = e1[0] * pv[0] + e1[1] * pv[1] + e1[2] * pv[2]; if (Math.Abs(det) < 1e-9) continue;
                    double[] tv = { o[0] - v0[0], o[1] - v0[1], o[2] - v0[2] };
                    double u = (tv[0] * pv[0] + tv[1] * pv[1] + tv[2] * pv[2]) / det; if (u < 0 || u > 1) continue;
                    double[] q = { tv[1] * e1[2] - tv[2] * e1[1], tv[2] * e1[0] - tv[0] * e1[2], tv[0] * e1[1] - tv[1] * e1[0] };
                    double v = (d[0] * q[0] + d[1] * q[1] + d[2] * q[2]) / det; if (v < 0 || u + v > 1) continue;
                    double dist = (e2[0] * q[0] + e2[1] * q[1] + e2[2] * q[2]) / det;
                    if (dist > 1e-4 && dist < best) { best = dist; bs = si; }
                }
            }
            if (bs < 0) { Console.WriteLine("no hit"); return 0; }
            var sf = g.Surfaces[bs]; int m = sf.MaterialIndex;
            Console.WriteLine($"hit surface {bs} at {best:0.00}: material {m} {(m >= 0 && m < bsp.CollisionMaterials.Count ? bsp.CollisionMaterials[m].RenderMethod?.Name : "?")} flags {sf.Flags}");
            return 0;
        }

        // phmoprobe <360 map>: every physics model with phantom types: its boxes and phantoms, all fields (reflection)
        public static int PhmoProbe(string[] a)
        {
            var cache = GameCache.Open(new FileInfo(a[1]));
            using var s = cache.OpenCacheRead();
            void Dump(object o, string path, int depth)
            {
                if (o == null || depth > 4) return;
                var t = o.GetType();
                if (t.IsPrimitive || t.IsEnum || o is string) { Console.WriteLine($"{path} = {o}"); return; }
                if (o is System.Collections.IList l) { for (int i = 0; i < l.Count && i < 4; i++) Dump(l[i], $"{path}[{i}]", depth + 1); return; }
                foreach (var f in t.GetFields()) Dump(f.GetValue(o), path + "/" + f.Name, depth + 1);
            }
            foreach (var t in cache.TagCache.NonNull().Where(t => t.IsInGroup("phmo")))
            {
                var pm = cache.Deserialize<PhysicsModel>(s, t);
                if (pm.PhantomTypes == null || pm.PhantomTypes.Count == 0) continue;
                if (a.Length > 2 && !t.Name.Contains(a[2], StringComparison.OrdinalIgnoreCase)) continue;
                Console.WriteLine($"== {t.Name} phantom types {pm.PhantomTypes.Count}");
                Dump(pm.Boxes, "Boxes", 0); Dump(pm.Phantoms, "Phantoms", 0); Dump(pm.Lists, "Lists", 0); Dump(pm.ListShapes, "ListShapes", 0);
            }
            return 0;
        }

        public static int Probe(string[] a)
        {
            var cache = GameCache.Open(new FileInfo(a[1]));
            using var s = cache.OpenCacheRead();
            foreach (var t in cache.TagCache.NonNull().Where(t => t.IsInGroup("sbsp") && (a.Length < 3 || t.Name.Contains(a[2], StringComparison.OrdinalIgnoreCase))))
            {
                var bsp = cache.Deserialize<ScenarioStructureBsp>(s, t);
                var r = cache.ResourceCache.GetStructureBspTagResources(bsp.CollisionBspResource);
                Console.WriteLine($"== {t.Name}: clusters {bsp.Clusters?.Count}, portals {bsp.ClusterPortals?.Count}, leaves {bsp.Leaves?.Count}, collision materials {bsp.CollisionMaterials?.Count}, instances {bsp.InstancedGeometryInstances?.Count}, definitions {r?.InstancedGeometry?.Count}");
                if (r?.CollisionBsps != null) foreach (var c in r.CollisionBsps)
                    Console.WriteLine($"   structure collision: surfaces {c.Surfaces?.Count}, planes {c.Planes?.Count}, 3D nodes {c.Bsp3dNodes?.Count}, leaves {c.Leaves?.Count}, vertices {c.Vertices?.Count}");
                if (r?.LargeCollisionBsps != null) foreach (var c in r.LargeCollisionBsps)
                    Console.WriteLine($"   large structure collision: surfaces {c.Surfaces?.Count}, planes {c.Planes?.Count}, 3D nodes {c.Bsp3dNodes?.Count}, leaves {c.Leaves?.Count}");
                Console.WriteLine($"   structure surfaces {bsp.StructureSurfaces?.Count}, large {bsp.LargeStructureSurfaces?.Count}, surface->triangle {bsp.StructureSurfaceToTriangleMapping?.Count}, fog planes {bsp.FogPlanes?.Count}, transparent planes {bsp.TransparentPlanes?.Count}, breakable {bsp.BreakableSurfaces?.Count}, conveyor {bsp.ConveyorSurfaces?.Count}, def surface planes {r?.InstancedGeometry?.Sum(d => d.SurfacePlanes?.Count ?? 0)}, def planes(tri map) {r?.InstancedGeometry?.Sum(d => d.Planes?.Count ?? 0)}");
                for (int i = 0; i < (bsp.CollisionMaterials?.Count ?? 0); i++)
                    Console.WriteLine($"   material {i}: {bsp.CollisionMaterials[i].RenderMethod?.Name} gm {bsp.CollisionMaterials[i].RuntimeGlobalMaterialIndex}");
                var inst = bsp.InstancedGeometryInstances ?? new();
                int withColl = 0;
                for (int i = 0; i < inst.Count; i++)
                {
                    var x = inst[i]; int d = x.DefinitionIndex; var def = r?.InstancedGeometry != null && d >= 0 && d < r.InstancedGeometry.Count ? r.InstancedGeometry[d] : null;
                    int sf = def?.CollisionInfo?.Surfaces?.Count ?? 0; if (sf > 0) withColl++;
                    if (a.Length > 3 || sf > 0)
                        Console.WriteLine($"   inst {i} '{cache.StringTable.GetString(x.Name)}' def {d} surfaces {sf} mesh {def?.MeshIndex} scale {x.Scale:0.###} pos {x.Matrix.m41:0.###},{x.Matrix.m42:0.###},{x.Matrix.m43:0.###} flags {x.Flags}");
                }
                Console.WriteLine($"   instances with collision: {withColl}");
            }
            return 0;
        }
    }
}
