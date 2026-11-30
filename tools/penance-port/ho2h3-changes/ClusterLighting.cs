// Reach structure parts lit per vertex -> Halo 3.
// Reach lights some structure (cluster) parts per vertex instead of from the lightmap texture: the part carries
// PerVertexLightmapPart, its vertices have no lightmap texcoords (the mesh's StaticPerPixel buffer stops before them, or
// is absent), and the cluster's lighting entry names a per-vertex buffer besides its lightmap image (Penance: 34,591
// cave-rock faces, ca_damnation_main_chamber2 / _wet). TagTool's Reach -> Halo Online port keeps that (ElDewrito draws
// such parts per vertex at run time); Halo 3 has one lighting mode per cluster, and no stock Halo 3 map has a cluster
// with a per-vertex buffer (riverworld, guardian, zanzibar, sandbox: 0 of their clusters). Unconverted, Halo 3 samples
// the lightmap for those faces with texcoords that are not there: black, faceted rock.
// Per cluster with per-vertex parts (HO2H3_CLUSTER_PER_VERTEX = flat (default) | native | off; native was tried in game
// and the rock drew exactly as before, so Halo 3 does not light a cluster from a per-vertex buffer):
//   native  when the per-vertex parts are the larger share of the cluster's triangles (water aside): the cluster's
//           lightmap image index is cleared so Halo 3 lights the whole cluster from the per-vertex buffer; the
//           lightmapped vertices' entries (0xCD filler in the package) take the colour of the nearest per-vertex vertex.
//   flat    otherwise (and for every such cluster in flat mode): the cluster stays lightmapped; its per-vertex vertices
//           get one lightmap texcoord, that of the lightmapped vertex nearest their centroid (all clusters share image 0),
//           so those faces are lit evenly from a real lightmap texel.
using System;
using System.Collections.Generic;
using System.Linq;
using TagTool.Cache;
using TagTool.Geometry;
using TagTool.Tags;
using TagTool.Tags.Definitions;
using TagTool.Tags.Resources;

namespace Ho2H3
{
    public static class ClusterLighting
    {
        // geometry definitions read (and changed) here, picked up by Resources.GeoDef instead of a second read
        public static readonly Dictionary<TagResourceReference, RenderGeometryApiResourceDefinition> Preloaded = new Dictionary<TagResourceReference, RenderGeometryApiResourceDefinition>();

        public static void Apply(GameCache cache, ScenarioLightmapBspData l, ScenarioStructureBsp sbsp, List<string> log)
        {
            string mode = Environment.GetEnvironmentVariable("HO2H3_CLUSTER_PER_VERTEX") ?? "flat";   // native changed nothing in game (test t2)
            if (mode == "off" || l?.Geometry?.Resource == null || l.ClusterStaticPerVertexLightingBuffers == null || sbsp?.Clusters == null) return;
            var geo = l.Geometry;
            if (!geo.Meshes.Any(m => m.Parts.Any(p => p.FlagsNew.HasFlag(Part.PartFlagsNew.PerVertexLightmapPart)))) return;
            var def = cache.ResourceCache.GetRenderGeometryApiResourceDefinition(geo.Resource); if (def?.VertexBuffers == null) return;
            Preloaded[geo.Resource] = def;
            VertexBufferDefinition VB(int i) => i >= 0 && i < def.VertexBuffers.Count ? def.VertexBuffers[i]?.Definition : null;
            static (float x, float y, float z) Pos(byte[] d, int stride, int v) => (BitConverter.ToSingle(d, v * stride), BitConverter.ToSingle(d, v * stride + 4), BitConverter.ToSingle(d, v * stride + 8));
            static float D2((float x, float y, float z) a, (float x, float y, float z) b) => (a.x - b.x) * (a.x - b.x) + (a.y - b.y) * (a.y - b.y) + (a.z - b.z) * (a.z - b.z);

            // every lightmapped cluster vertex (position, lightmap texcoord bytes), for the flat mode's borrowed texcoord
            var lit = new List<((float x, float y, float z) p, byte[] uv)>();
            foreach (var c in sbsp.Clusters)
            {
                if (c.MeshIndex < 0 || c.MeshIndex >= geo.Meshes.Count) continue; var m = geo.Meshes[c.MeshIndex];
                var v0 = VB(m.VertexBufferIndices[0]); var v1 = VB(m.VertexBufferIndices[1]);
                if (v0?.Data?.Data == null || v1?.Data?.Data == null || v0.Count == 0 || v1.Count == 0) continue;
                int s0 = v0.Data.Data.Length / v0.Count, s1 = v1.Data.Data.Length / v1.Count;
                for (int v = 0; v < Math.Min(v0.Count, v1.Count); v += 3) lit.Add((Pos(v0.Data.Data, s0, v), v1.Data.Data.Skip(v * s1).Take(s1).ToArray()));
            }

            int nNative = 0, nFlat = 0, faces = 0, filled = 0, skipped = 0;
            for (int ci = 0; ci < l.ClusterStaticPerVertexLightingBuffers.Count && ci < sbsp.Clusters.Count; ci++)
            {
                int mi = sbsp.Clusters[ci].MeshIndex; if (mi < 0 || mi >= geo.Meshes.Count) continue;
                var m = geo.Meshes[mi];
                var pvParts = m.Parts.Where(p => p.FlagsNew.HasFlag(Part.PartFlagsNew.PerVertexLightmapPart)).ToList();
                if (pvParts.Count == 0) continue;
                var e = l.ClusterStaticPerVertexLightingBuffers[ci]; int spv = e.StaticPerVertexLightingIndex;
                var pvb = spv >= 0 && spv < l.StaticPerVertexLightingBuffers.Count ? VB(l.StaticPerVertexLightingBuffers[spv].VertexBufferIndex) : null;
                var main = VB(m.VertexBufferIndices[0]); var uvb = VB(m.VertexBufferIndices[1]);
                var ib = m.IndexBufferIndices[0] >= 0 && m.IndexBufferIndices[0] < def.IndexBuffers.Count ? def.IndexBuffers[m.IndexBufferIndices[0]]?.Definition : null;
                if (main?.Data?.Data == null || main.Count == 0 || ib?.Data?.Data == null) { skipped++; continue; }
                int n = main.Count, s0 = main.Data.Data.Length / n; byte[] idx = ib.Data.Data;
                var isPv = new bool[n];
                foreach (var p in pvParts) for (int q = p.FirstIndex; q < p.FirstIndex + p.IndexCount && q * 2 + 1 < idx.Length; q++) { int v = BitConverter.ToUInt16(idx, q * 2); if (v < n) isPv[v] = true; }
                var pvVerts = Enumerable.Range(0, n).Where(v => isPv[v]).ToList(); if (pvVerts.Count == 0) { skipped++; continue; }
                int pvIdx = pvParts.Sum(p => (int)p.IndexCount);
                int ppIdx = m.Parts.Where(p => !p.FlagsNew.HasFlag(Part.PartFlagsNew.PerVertexLightmapPart) && !p.FlagsNew.HasFlag(Part.PartFlagsNew.IsWaterSurface)).Sum(p => (int)p.IndexCount);
                bool native = mode == "native" && pvb?.Data?.Data != null && pvb.Count == n && pvIdx >= ppIdx;
                if (native)
                {
                    byte[] d = pvb.Data.Data; int sp = d.Length / n;
                    for (int v = 0; v < n; v++)
                    {
                        if (isPv[v]) continue;
                        var p = Pos(main.Data.Data, s0, v); int best = pvVerts[0]; float bd = float.MaxValue;
                        foreach (int w in pvVerts) { float dd = D2(p, Pos(main.Data.Data, s0, w)); if (dd < bd) { bd = dd; best = w; } }
                        Buffer.BlockCopy(d, best * sp, d, v * sp, sp); filled++;
                    }
                    e.LightmapBitmapsImageIndex = -1; nNative++;
                    // the mesh keeps its lightmap texcoord buffer: Halo 3's water draw (sub_824631C0) binds slot 1 of a water
                    // mesh unconditionally, and a missing one is a null read (test build t1 crashed that way)
                }
                else
                {
                    if (lit.Count == 0) { skipped++; continue; }
                    (float x, float y, float z) cen = (0, 0, 0);
                    foreach (int v in pvVerts) { var p = Pos(main.Data.Data, s0, v); cen = (cen.x + p.x / pvVerts.Count, cen.y + p.y / pvVerts.Count, cen.z + p.z / pvVerts.Count); }
                    byte[] uv = lit[0].uv; float bd = float.MaxValue;
                    foreach (var (p, u) in lit) { float dd = D2(cen, p); if (dd < bd) { bd = dd; uv = u; } }
                    int s1 = uv.Length; var data = new byte[n * s1];
                    if (uvb?.Data?.Data != null && uvb.Count > 0 && uvb.Data.Data.Length / uvb.Count == s1) Buffer.BlockCopy(uvb.Data.Data, 0, data, 0, Math.Min(uvb.Count, n) * s1);
                    int have = uvb?.Count ?? 0;
                    for (int v = 0; v < n; v++) if (isPv[v] || v >= have) Buffer.BlockCopy(uv, 0, data, v * s1, s1);
                    if (uvb != null) { uvb.Count = n; uvb.Data = new TagData(data); }
                    else
                    {
                        def.VertexBuffers.Add(new D3DStructure<VertexBufferDefinition> { Definition = new VertexBufferDefinition { Count = n, Format = VertexBufferFormat.StaticPerPixel, VertexSize = (short)s1, Data = new TagData(data) } });
                        m.VertexBufferIndices[1] = (short)(def.VertexBuffers.Count - 1);
                    }
                    e.StaticPerVertexLightingIndex = -1; nFlat++;
                }
                foreach (var p in pvParts) { p.FlagsNew &= ~Part.PartFlagsNew.PerVertexLightmapPart; faces += p.IndexCount / 3; }
            }
            log.Add($"cluster lighting ({mode}): {nNative} clusters lit from their per-vertex buffer ({filled} lightmapped vertices given the nearest per-vertex colour), {nFlat} kept lightmapped with one borrowed texcoord for their per-vertex vertices, {skipped} left alone; {faces} per-vertex faces in all");
        }
    }
}
