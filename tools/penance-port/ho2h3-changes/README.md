# ho2h3 changes made for Penance (to merge upstream)

`tools\ho2h3` belongs to the Reflection session, so Penance was built with a private copy of the converter
(`C:\Programming\GitHub\OpenH3M\.local\penance\ho2h3-src`, built to `.local\penance\ho2h3-bin-fix`, used by
`tools\penance-port\build.sh`). These are the changes in that copy, kept here so they can be merged into `tools\ho2h3`.
Nothing here is Penance-specific except where noted; each applies to any Halo Online -> Halo 3 conversion.

New files (copy into `tools\ho2h3`):

| File | What it fixes |
|---|---|
| `WaterStreams.cs` | Water never tessellated or drew right: the converter dropped every `TesselatedWaterParameters` buffer and read the water vertex buffer at the wrong stride. Rebuilds both in Halo 3's 360 layout (12-byte water triangle indices, 36-byte parameters), checked against stock Valhalla. |
| `LightmapBake.cs` | Reach lights some structure parts per vertex (black faceted rock in Halo 3, which lights clusters only from the lightmap). Writes the per-vertex lighting into the lightmap: one 4x4 texel block per triangle in a strip under the atlas, compressed with TagTool's own lightmap compressor on the atlas's scales. |
| `ClusterLighting.cs` | Earlier fallbacks for the same problem (flat: borrow one lightmap texel; native: clear the image index - did nothing in game). Used only when `HO2H3_CLUSTER_PER_VERTEX` is `flat` / `native`. |
| `ReachWater.cs` | Reach water shaders were copied into Halo 3's water program unchanged and drew opaque, flat and dark. Translates the values for Halo 3's formulas (read from HaloShaderGenerator's water_shading.fx vs water_shading_reach.fx). `HO2H3_REACH_WATER=off` disables. |

Hooks in existing files: `ho2h3-hooks.diff` (against `tools\ho2h3` at commit ec269b6; only these hunks):

- `CollSwap.cs`: portal plane indices refer to the source (large) collision planes, not the converted ones; mapping them
  against the converted planes left walls undrawn (Penance: arch and walls missing).
- `Geometry.cs`: use `WaterStreams.Prebuilt` buffers when present.
- `Resources.cs`: run `WaterStreams.Fix` when a geometry definition is read; reuse `ClusterLighting.Preloaded`
  definitions; replace lightmap images by `LightmapBake.BitmapOverride`.
- `Lightmaps.cs`: run `LightmapBake.Apply` (default) or `ClusterLighting.Apply` before the structure takes its lightmap
  geometry.
- `Shaders.cs`: run `ReachWater.Translate` for Reach water shaders after the constants are laid out.

Results and evidence: `tools\map-review\penance-study.md` (v8-v10 sections); shared rules:
`tools\warlock-conversion\REACH-CONVERSION-PROCESS.md` (2026-11-29 Penance section).
