// Water surface vertex streams, Halo Online -> Halo 3 (360).
// Stock Halo 3 (Valhalla riverworld mesh 81, read back with TagTool): a mesh with a water part carries
//   slot 6  WaterTriangleIndices       12 bytes per water triangle: three (mesh vertex, water vertex) big-endian ushort pairs
//   slot 7  TesselatedWaterParameters  36 bytes per water vertex: local info xy, 16 bytes (TagTool keeps only the first
//                                      float, "LocalInfoPadd"), base texcoord xy, pad; one entry per distinct mesh vertex
//                                      of the water part (the part's vertex count)
// Halo Online stores both de-indexed and laid out parallel to the index buffer (TagTool RenderGeometryConverter.
// ConvertWaterMesh): slot 6 holds a full vertex per index position (0x34 bytes each, labelled World) and slot 7 six floats
// per index position (0x18 bytes each inside a 0x24-per-entry buffer). Without this pass the converter read slot 6 as World
// vertices at the wrong stride and dropped slot 7 (format not handled -> 1-vertex dummy), so water never tessellated.
// Here both are rebuilt in the 360 layout from the mesh index buffer and the Halo Online parameters, and handed to
// GeometryConvert.Convert as ready-made buffers (Prebuilt).
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using TagTool.Geometry;
using TagTool.Tags.Resources;

namespace Ho2H3
{
    public static class WaterStreams
    {
        public static readonly Dictionary<VertexBufferDefinition, (byte[] data, int stride, int count, int format)> Prebuilt =
            new Dictionary<VertexBufferDefinition, (byte[] data, int stride, int count, int format)>(ReferenceEqualityComparer.Instance);

        public static void Fix(RenderGeometry geo, RenderGeometryApiResourceDefinition def, List<string> log, string where)
        {
            if (geo?.Meshes == null || def?.VertexBuffers == null || def.IndexBuffers == null) return;
            VertexBufferDefinition VB(int i) => i >= 0 && i < def.VertexBuffers.Count ? def.VertexBuffers[i]?.Definition : null;
            int done = 0, tris = 0, verts = 0; double worst = 0;
            for (int mi = 0; mi < geo.Meshes.Count; mi++)
            {
                var m = geo.Meshes[mi];
                var v6 = VB(m.VertexBufferIndices[6]); var v7 = VB(m.VertexBufferIndices[7]); var v0 = VB(m.VertexBufferIndices[0]);
                if (v6?.Data?.Data == null || v7?.Data?.Data == null || v7.Format != VertexBufferFormat.TesselatedWaterParameters) continue;
                int ibi = m.IndexBufferIndices[0];
                var ib = ibi >= 0 && ibi < def.IndexBuffers.Count ? def.IndexBuffers[ibi]?.Definition : null;
                if (ib?.Data?.Data == null || ib.Format != IndexBufferFormat.TriangleList) { log.Add($"water {where}: mesh {mi} has no triangle-list index buffer; water streams left as they are"); continue; }
                byte[] idx = ib.Data.Data, par = v7.Data.Data, wv = v6.Data.Data, mv = v0?.Data?.Data;
                int stride0 = mv != null && v0.Count > 0 ? mv.Length / v0.Count : 0;
                var parts = m.Parts.Where(p => p.FlagsNew.HasFlag(Part.PartFlagsNew.IsWaterSurface)).OrderBy(p => (int)p.FirstIndex).ToList();
                var tri = new MemoryStream(); var prm = new MemoryStream(); var waterOf = new Dictionary<int, int>(); bool ok = parts.Count > 0; int t = 0;
                foreach (var p in parts)
                {
                    int f = p.FirstIndex, n = p.IndexCount; int before = waterOf.Count;
                    if ((f + n) * 2 > idx.Length || (f + n) * 0x18 > par.Length) { ok = false; break; }
                    for (int q = f; q + 2 < f + n; q += 3)
                    {
                        for (int j = 0; j < 3; j++)
                        {
                            int at = q + j; int vi = BitConverter.ToUInt16(idx, at * 2);
                            if (!waterOf.TryGetValue(vi, out int w))
                            {
                                w = waterOf.Count; waterOf[vi] = w;
                                void F(int k) { int o = at * 0x18 + k * 4; prm.WriteByte(par[o + 3]); prm.WriteByte(par[o + 2]); prm.WriteByte(par[o + 1]); prm.WriteByte(par[o]); }
                                F(0); F(1); F(2); prm.Write(new byte[12], 0, 12); F(3); F(4); F(5);
                            }
                            tri.WriteByte((byte)(vi >> 8)); tri.WriteByte((byte)vi); tri.WriteByte((byte)(w >> 8)); tri.WriteByte((byte)w);
                            // evidence: the Halo Online water vertex at this index position is the mesh vertex the index names
                            if (mv != null && at * 0x34 + 12 <= wv.Length && vi * stride0 + 12 <= mv.Length)
                                for (int k = 0; k < 3; k++) worst = Math.Max(worst, Math.Abs(BitConverter.ToSingle(wv, at * 0x34 + k * 4) - BitConverter.ToSingle(mv, vi * stride0 + k * 4)));
                        }
                        t++;
                    }
                    p.VertexCount = (ushort)(waterOf.Count - before);   // stock: the water part's vertex count is its water vertex count
                }
                if (!ok || t == 0 || waterOf.Count > 65535) { log.Add($"water {where}: mesh {mi} water part outside its buffers; water streams left as they are"); continue; }
                Prebuilt[v6] = (tri.ToArray(), 12, t, (int)VertexBufferFormat.WaterTriangleIndices);
                Prebuilt[v7] = (prm.ToArray(), 36, waterOf.Count, (int)VertexBufferFormat.TesselatedWaterParameters);
                done++; tris += t; verts += waterOf.Count;
            }
            if (done > 0) log.Add($"water {where}: {done} meshes, {tris} triangles / {verts} water vertices rewritten as Halo 3 water triangle indices + tessellation parameters (largest position difference between a Halo Online water vertex and the mesh vertex its index names: {worst:0.#####})");
        }
    }
}
