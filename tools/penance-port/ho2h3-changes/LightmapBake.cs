// Reach per-vertex structure lighting -> Halo 3 lightmap texels.
// Reach lights some structure parts per vertex (see ClusterLighting.cs: no lightmap texcoords, a per-vertex colour buffer
// per cluster; Penance: 34,633 cave-rock faces). Halo 3 lights a cluster from the lightmap texture only (cluster
// per-vertex entries are not honoured: test t2), so the per-vertex lighting is written INTO the lightmap:
//   - TagTool's Reach port stores each such vertex as five RGBE colours (VmfConversion.CompressStaticPerVertex): colour 1
//     = dominant light intensity, colours 2-5 = linear SH coefficients 0-3; its Reach lightmap converter writes the SAME
//     quantities per texel (ReachLightmapConverter: coefficient images 0-3 and the intensity image). So a vertex's
//     colours are exactly one texel's values.
//   - Each per-vertex triangle gets its own 4x4 texel block in a strip appended below the lightmap (image 0 grows from
//     W x H to W x (H + strip); every existing lightmap texcoord V is rescaled by H / (H + strip)). Its three corners
//     sit on the centres of texels (1,1), (2,1), (1,2) of the block; texel (2,2) = B + C - A, so bilinear filtering
//     inside the triangle reproduces the linear interpolation per-vertex lighting has; the rim texels repeat them.
//     The triangle's vertices are un-shared (a vertex keeps its slot for the first triangle that uses it, later uses
//     get a copy), since each triangle needs its own texcoords.
//   - The strip is compressed with TagTool's own LightmapCompressor (the encoder behind the existing texels). A
//     calibration block holding each image's existing luminance scale keeps the strip on the same scale as the atlas.
// Water: the Halo 3 water program multiplies the water colour by saturate(lightmap coefficient 0), Reach's by
// 1 + that (ReachWater.cs). The water vertices' texcoords are pointed at one full-white block of the strip, and the
// mean value they had is recorded per water shader (ReachWater.LightmapGain) for the colour coefficient.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using TagTool.Cache;
using TagTool.Common;
using TagTool.Geometry;
using TagTool.Lighting;
using TagTool.Tags;
using TagTool.Tags.Definitions;

namespace Ho2H3
{
    public static class LightmapBake
    {
        // lightmap bitmap tag name -> replacement top image (picked up by Resources.PrepareBitmap)
        public static readonly Dictionary<string, (int w, int h, byte[] primary)> BitmapOverride = new Dictionary<string, (int, int, byte[])>(StringComparer.OrdinalIgnoreCase);

        static RealRgbColor Rgbe(byte[] d, int at)   // Halo Online per-vertex colour (TagTool DecodePixel32 + FromRgbe, signed)
        {
            float r = (sbyte)(byte)(d[at] - 0x7F) / 127f, g = (sbyte)(byte)(d[at + 1] - 0x7F) / 127f, b = (sbyte)(byte)(d[at + 2] - 0x7F) / 127f;
            float m = (float)Math.Pow(2.0, (sbyte)(byte)(d[at + 3] - 0x7F) / 4.0);
            return new RealRgbColor(r * m, g * m, b * m);
        }

        static (float r, float g, float b, float a) Dxt5Texel(byte[] d, int sliceAt, int w, int x, int y)
        {
            int o = sliceAt + ((y / 4) * (w / 4) + x / 4) * 16, t = (y % 4) * 4 + x % 4;
            int a0 = d[o], a1 = d[o + 1]; ulong bits = 0; for (int k = 0; k < 6; k++) bits |= (ulong)d[o + 2 + k] << (8 * k);
            int ai = (int)((bits >> (3 * t)) & 7); float a;
            if (ai == 0) a = a0; else if (ai == 1) a = a1;
            else if (a0 > a1) a = ((8 - ai) * a0 + (ai - 1) * a1) / 7f;
            else a = ai == 6 ? 0 : ai == 7 ? 255 : ((6 - ai) * a0 + (ai - 1) * a1) / 5f;
            int c0 = d[o + 8] | d[o + 9] << 8, c1 = d[o + 10] | d[o + 11] << 8; uint ci = BitConverter.ToUInt32(d, o + 12); int code = (int)((ci >> (2 * t)) & 3);
            static (float, float, float) C(int c) => (((c >> 11) & 31) / 31f, ((c >> 5) & 63) / 63f, (c & 31) / 31f);
            var (r0, g0, b0) = C(c0); var (r1, g1, b1) = C(c1); float f = code == 0 ? 0 : code == 1 ? 1 : code == 2 ? 1 / 3f : 2 / 3f;
            return (r0 + (r1 - r0) * f, g0 + (g1 - g0) * f, b0 + (b1 - b0) * f, a / 255f);
        }

        public static bool Apply(GameCache cache, Stream stream, ScenarioLightmapBspData l, ScenarioStructureBsp sbsp, List<string> log)
        {
            var geo = l?.Geometry; if (geo?.Resource == null || sbsp?.Clusters == null || l.ClusterStaticPerVertexLightingBuffers == null) return false;
            bool anyPv = geo.Meshes.Any(m => m.Parts.Any(p => p.FlagsNew.HasFlag(Part.PartFlagsNew.PerVertexLightmapPart)));
            if (!anyPv) return false;
            if (l.LightmapSHCoefficientsBitmap == null || l.LightmapDominantLightDirectionBitmap == null) { log.Add("lightmap bake: no lightmap bitmaps"); return false; }
            var shB = cache.Deserialize<Bitmap>(stream, l.LightmapSHCoefficientsBitmap); var inB = cache.Deserialize<Bitmap>(stream, l.LightmapDominantLightDirectionBitmap);
            var shD = cache.ResourceCache.GetBitmapTextureInteropResource(shB.HardwareTextures[0])?.Texture?.Definition; var inD = cache.ResourceCache.GetBitmapTextureInteropResource(inB.HardwareTextures[0])?.Texture?.Definition;
            if (shD?.PrimaryResourceData?.Data == null || inD?.PrimaryResourceData?.Data == null) { log.Add("lightmap bake: lightmap bitmap data missing"); return false; }
            int W = shD.Bitmap.Width, H = shD.Bitmap.Height; byte[] shP = shD.PrimaryResourceData.Data, inP = inD.PrimaryResourceData.Data; int slice = W * H;
            if (shB.Images.Count != 1 || inB.Images.Count != 1 || shD.Bitmap.Depth != 8 || inD.Bitmap.Depth != 2 || inD.Bitmap.Width != W || inD.Bitmap.Height != H || W % 4 != 0 || H % 4 != 0 || shP.Length != 8 * slice || inP.Length != 2 * slice
                || shB.Images[0].Format != TagTool.Bitmaps.BitmapFormat.Dxt5 || inB.Images[0].Format != TagTool.Bitmaps.BitmapFormat.Dxt5)
            { log.Add($"lightmap bake: lightmap layout not the expected single DXT5 {W}x{H} x8 / x2 image; not applied"); return false; }
            float[] S = l.CoefficientsMapScale.Take(5).Select(x => x.Scale).ToArray();

            var def = cache.ResourceCache.GetRenderGeometryApiResourceDefinition(geo.Resource); if (def?.VertexBuffers == null) return false;
            ClusterLighting.Preloaded[geo.Resource] = def;
            VertexBufferDefinition VB(int i) => i >= 0 && i < def.VertexBuffers.Count ? def.VertexBuffers[i]?.Definition : null;
            IndexBufferDefinition IB(Mesh m) => m.IndexBufferIndices[0] >= 0 && m.IndexBufferIndices[0] < def.IndexBuffers.Count ? def.IndexBuffers[m.IndexBufferIndices[0]]?.Definition : null;

            // 1. the clusters to bake, and the strip size
            var jobs = new List<(int ci, Mesh m, List<Part> parts, VertexBufferDefinition pvb)>(); int tris = 0, skipped = 0;
            for (int ci = 0; ci < l.ClusterStaticPerVertexLightingBuffers.Count && ci < sbsp.Clusters.Count; ci++)
            {
                int mi = sbsp.Clusters[ci].MeshIndex; if (mi < 0 || mi >= geo.Meshes.Count) continue; var m = geo.Meshes[mi];
                var parts = m.Parts.Where(p => p.FlagsNew.HasFlag(Part.PartFlagsNew.PerVertexLightmapPart)).ToList(); if (parts.Count == 0) continue;
                var e = l.ClusterStaticPerVertexLightingBuffers[ci]; int spv = e.StaticPerVertexLightingIndex;
                var pvb = spv >= 0 && spv < l.StaticPerVertexLightingBuffers.Count ? VB(l.StaticPerVertexLightingBuffers[spv].VertexBufferIndex) : null;
                var main = VB(m.VertexBufferIndices[0]); var ib = IB(m); int t = parts.Sum(p => p.IndexCount / 3);
                if (main?.Data?.Data == null || ib?.Data?.Data == null || ib.Format != IndexBufferFormat.TriangleList || pvb?.Data?.Data == null || pvb.Count != main.Count || pvb.Data.Data.Length != main.Count * 20 || main.Count + 3 * t > 65535) { skipped++; continue; }
                jobs.Add((ci, m, parts, pvb)); tris += t;
            }
            if (jobs.Count == 0) { log.Add($"lightmap bake: no cluster usable ({skipped} skipped)"); return false; }
            int bw = W / 4, blocks = tris + 2, hs = ((blocks + bw - 1) / bw) * 4, H2 = H + hs;
            var img = new RealRgbColor[5][]; for (int i = 0; i < 5; i++) img[i] = new RealRgbColor[W * hs];
            void Block(int k, int i, RealRgbColor a, RealRgbColor b, RealRgbColor c)
            {
                int bx = (k % bw) * 4, by = (k / bw) * 4; var d4 = new RealRgbColor(b.Red + c.Red - a.Red, b.Green + c.Green - a.Green, b.Blue + c.Blue - a.Blue);
                for (int y = 0; y < 4; y++) for (int x = 0; x < 4; x++)
                {
                    int cx = Math.Clamp(x, 1, 2), cy = Math.Clamp(y, 1, 2); var v = cx == 1 ? (cy == 1 ? a : c) : (cy == 1 ? b : d4);
                    float len = (float)Math.Sqrt(v.Red * v.Red + v.Green * v.Green + v.Blue * v.Blue);
                    if (len > S[i] * 0.999f && len > 0) { float f = S[i] * 0.999f / len; v = new RealRgbColor(v.Red * f, v.Green * f, v.Blue * f); }
                    img[i][(by + y) * W + bx + x] = v;
                }
            }
            (float u, float v) Corner(int k, int j) => (((k % bw) * 4 + (j == 1 ? 2.5f : 1.5f)) / W, (H + (k / bw) * 4 + (j == 2 ? 2.5f : 1.5f)) / H2);
            for (int i = 0; i < 5; i++) { var cal = new RealRgbColor(S[i], 0, 0); int bx = 0; for (int y = 0; y < 4; y++) for (int x = 0; x < 4; x++) img[i][y * W + bx + x] = cal; }   // block 0: each image's scale
            var white = new RealRgbColor(1.25f, 1.25f, 1.25f); Block(1, 0, white, white, white);                                                                                  // block 1: full white for water
            (float u, float v) whiteUv = (((1 % bw) * 4 + 2f) / W, (H + (1 / bw) * 4 + 2f) / H2);

            // 2. water: the mean lightmap value under each water shader, read before any texcoord moves
            var waterVerts = new List<(VertexBufferDefinition uv, List<int> verts)>(); var gainSum = new Dictionary<string, (double sum, int n)>(StringComparer.OrdinalIgnoreCase);
            foreach (var c in sbsp.Clusters)
            {
                if (c.MeshIndex < 0 || c.MeshIndex >= geo.Meshes.Count) continue; var m = geo.Meshes[c.MeshIndex];
                var wparts = m.Parts.Where(p => p.FlagsNew.HasFlag(Part.PartFlagsNew.IsWaterSurface)).ToList(); if (wparts.Count == 0) continue;
                var uvb = VB(m.VertexBufferIndices[1]); var ib = IB(m); if (uvb?.Data?.Data == null || ib?.Data?.Data == null) continue;
                var set = new HashSet<int>();
                foreach (var p in wparts)
                {
                    string shader = p.MaterialIndex >= 0 && p.MaterialIndex < sbsp.Materials.Count ? sbsp.Materials[p.MaterialIndex].RenderMethod?.Name : null;
                    for (int q = p.FirstIndex; q < p.FirstIndex + p.IndexCount; q++)
                    {
                        int v = BitConverter.ToUInt16(ib.Data.Data, q * 2); if (v >= uvb.Count || !set.Add(v) || shader == null) continue;
                        int x = Math.Clamp((int)(BitConverter.ToSingle(uvb.Data.Data, v * 8) * W), 0, W - 1), y = Math.Clamp((int)(BitConverter.ToSingle(uvb.Data.Data, v * 8 + 4) * H), 0, H - 1);
                        var t0 = Dxt5Texel(shP, 0, W, x, y); var t1 = Dxt5Texel(shP, slice, W, x, y); float L = t0.a * t1.a * S[0];
                        double mean = (Math.Clamp(((t0.r + t1.r) * 2 - 2) * L, 0, 1) + Math.Clamp(((t0.g + t1.g) * 2 - 2) * L, 0, 1) + Math.Clamp(((t0.b + t1.b) * 2 - 2) * L, 0, 1)) / 3;
                        gainSum.TryGetValue(shader, out var o); gainSum[shader] = (o.sum + mean, o.n + 1);
                    }
                }
                waterVerts.Add((uvb, set.ToList()));
            }
            foreach (var kv in gainSum) ReachWater.LightmapGain[kv.Key] = 1 + (float)(kv.Value.sum / Math.Max(1, kv.Value.n));

            // 3. every existing lightmap texcoord: V rescaled for the taller image
            float vs = H / (float)H2; int rescaled = 0;
            foreach (var vb in def.VertexBuffers.Select(x => x?.Definition).Where(x => x?.Data?.Data != null && x.Format == VertexBufferFormat.StaticPerPixel).Distinct())
            { var d = vb.Data.Data; for (int k = 0; k + 8 <= d.Length; k += 8) Buffer.BlockCopy(BitConverter.GetBytes(BitConverter.ToSingle(d, k + 4) * vs), 0, d, k + 4, 4); rescaled++; }
            foreach (var (uvb, verts) in waterVerts) foreach (int v in verts) { Buffer.BlockCopy(BitConverter.GetBytes(whiteUv.u), 0, uvb.Data.Data, v * 8, 4); Buffer.BlockCopy(BitConverter.GetBytes(whiteUv.v), 0, uvb.Data.Data, v * 8 + 4, 4); }

            // 4. per-vertex triangles: un-share, texel blocks, texcoords
            int next = 2, added = 0;
            foreach (var (ci, m, parts, pvb) in jobs)
            {
                var main = VB(m.VertexBufferIndices[0]); var uvb = VB(m.VertexBufferIndices[1]); var ib = IB(m); byte[] idx = ib.Data.Data, vd = main.Data.Data, pd = pvb.Data.Data;
                int n = main.Count, s0 = vd.Length / n; var other = new bool[n]; var claimed = new bool[n];
                foreach (var p in m.Parts.Where(x => !parts.Contains(x))) for (int q = p.FirstIndex; q < p.FirstIndex + p.IndexCount && q * 2 + 1 < idx.Length; q++) { int v = BitConverter.ToUInt16(idx, q * 2); if (v < n) other[v] = true; }
                var extra = new MemoryStream(); var uvs = new Dictionary<int, (float u, float v)>(); int nv = n;
                foreach (var p in parts)
                {
                    var used = new HashSet<int>();
                    for (int q = p.FirstIndex; q + 2 < p.FirstIndex + p.IndexCount; q += 3)
                    {
                        int k = next++; var col = new RealRgbColor[3][];
                        for (int j = 0; j < 3; j++) { int v = BitConverter.ToUInt16(idx, (q + j) * 2); col[j] = new RealRgbColor[5]; for (int c5 = 0; c5 < 5; c5++) col[j][c5] = Rgbe(pd, v * 20 + c5 * 4); }
                        for (int i = 0; i < 4; i++) Block(k, i, col[0][i + 1], col[1][i + 1], col[2][i + 1]);   // coefficient images 0-3 <- colours 2-5
                        Block(k, 4, col[0][0], col[1][0], col[2][0]);                                            // intensity image <- colour 1
                        for (int j = 0; j < 3; j++)
                        {
                            int v = BitConverter.ToUInt16(idx, (q + j) * 2), to;
                            if (!other[v] && !claimed[v]) { claimed[v] = true; to = v; } else { to = nv++; extra.Write(vd, v * s0, s0); }
                            idx[(q + j) * 2] = (byte)to; idx[(q + j) * 2 + 1] = (byte)(to >> 8); uvs[to] = Corner(k, j); used.Add(to);
                        }
                    }
                    p.FlagsNew &= ~Part.PartFlagsNew.PerVertexLightmapPart; p.VertexCount = (ushort)Math.Min(65535, used.Count);
                }
                added += nv - n;
                var nd = new byte[nv * s0]; Buffer.BlockCopy(vd, 0, nd, 0, vd.Length); var ex = extra.ToArray(); Buffer.BlockCopy(ex, 0, nd, vd.Length, ex.Length);
                main.Data = new TagData(nd); main.Count = nv;
                var ud = new byte[nv * 8]; int have = 0;
                if (uvb?.Data?.Data != null) { have = Math.Min(uvb.Count, nv); Buffer.BlockCopy(uvb.Data.Data, 0, ud, 0, have * 8); }
                for (int v = 0; v < nv; v++)
                {
                    (float u, float v) t = uvs.TryGetValue(v, out var got) ? got : whiteUv;
                    if (v < have && !uvs.ContainsKey(v)) continue;
                    Buffer.BlockCopy(BitConverter.GetBytes(t.u), 0, ud, v * 8, 4); Buffer.BlockCopy(BitConverter.GetBytes(t.v), 0, ud, v * 8 + 4, 4);
                }
                if (uvb != null) { uvb.Count = nv; uvb.Data = new TagData(ud); }
                else
                {
                    def.VertexBuffers.Add(new D3DStructure<VertexBufferDefinition> { Definition = new VertexBufferDefinition { Count = nv, Format = VertexBufferFormat.StaticPerPixel, VertexSize = 8, Data = new TagData(ud) } });
                    m.VertexBufferIndices[1] = (short)(def.VertexBuffers.Count - 1);
                }
                l.ClusterStaticPerVertexLightingBuffers[ci].StaticPerVertexLightingIndex = -1;
            }

            // 5. the strip, compressed like the rest of the lightmap, appended under every slice
            var comp = new LightmapCompressor(); var tasks = Enumerable.Range(0, 5).Select(i => new LightmapCompressionTask(i, img[i], W, hs)).ToList();
            foreach (var t in tasks) comp.AddTask(t); comp.Run();
            int strip = W * hs, slice2 = W * H2; var sh2 = new byte[8 * slice2]; var in2 = new byte[2 * slice2];
            for (int z = 0; z < 8; z++) { Buffer.BlockCopy(shP, z * slice, sh2, z * slice2, slice); Buffer.BlockCopy(z % 2 == 0 ? tasks[z / 2].Dxt0 : tasks[z / 2].Dxt1, 0, sh2, z * slice2 + slice, strip); }
            for (int z = 0; z < 2; z++) { Buffer.BlockCopy(inP, z * slice, in2, z * slice2, slice); Buffer.BlockCopy(z == 0 ? tasks[4].Dxt0 : tasks[4].Dxt1, 0, in2, z * slice2 + slice, strip); }
            BitmapOverride[l.LightmapSHCoefficientsBitmap.Name] = (W, H2, sh2); BitmapOverride[l.LightmapDominantLightDirectionBitmap.Name] = (W, H2, in2);
            log.Add($"lightmap bake: {jobs.Count} clusters, {tris} per-vertex triangles written as 4x4 texel blocks ({skipped} clusters skipped); lightmap {W}x{H} -> {W}x{H2} (+{(8 + 2) * strip / 1048576.0:0.0} MB), {rescaled} texcoord buffers rescaled, {added} vertices added by un-sharing; " +
                    $"strip luminance scales {string.Join(" / ", tasks.Select(t => t.MaxL.ToString("0.###")))} against the lightmap's {string.Join(" / ", S.Select(x => x.ToString("0.###")))}; " +
                    $"water lightmap gain {string.Join(", ", ReachWater.LightmapGain.Select(kv => Path.GetFileName(kv.Key.Replace('\\', '/')) + " x" + kv.Value.ToString("0.###")))}");
            return true;
        }
    }
}
