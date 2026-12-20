# Penance (Halo: Reach) — conversion candidate study, 2026-11-28

Study only: read and measured, nothing built, extracted, installed or run in the game.

## Verdict

**Go, with caveats.** Penance is not "simple" in raw weight. It has about 650,000 triangles counting every placed copy,
the same as Sky Bridge. But triangles were ruled out as the slowdown cause. What slowed Sky Bridge and Reactor is the
number of separately drawn pieces, and on that measure Penance looks like a stock Halo 3 map: about 1,600 pieces from a
typical spot, between High Ground and Last Resort, and half of Reactor's. Expect stock-like frame rate, but that has not
been measured. The real work is collision (over Halo 3's format limits, as Battle Canyon was), the Reach lighting models
on 70 of its 82 standard materials, the waterfall and its effects, and the door switch and grav lifts.

## Source

- Original: Penance, Halo: Reach Anniversary map pack (2011), a remake of Halo: CE's Damnation (Bungie, 2001). Scenario
  `levels\dlc\cex_damnation\cex_damnation`, one BSP. Reach developer credit: Certain Affinity, the same as the project's
  Battle Canyon entry (`tools\warlock-conversion\MAP-CREDITS.md`). Not checked separately for Penance.
- **Official Reach Editing Kit source exists**: `Z:\SteamLibrary\steamapps\common\HREK\HREK.7z` holds
  `tags\levels\dlc\cex_damnation\` (scenario, 98 MB structure BSP, lighting info, lightmap data, 97 shaders, 55 bitmaps,
  effects, sounds, decorators; about 380 MB). It has not been extracted. The local unpack
  `C:\Programming\GitHub\OpenH3M\.local\asset-kit-hrek\` has only `52_ivory_tower`.
- Halo Online form: `C:\Programming\GitHub\OpenH3M\.local\reference\eldewrito-reach-amp\reach_advanced_multiplayer_v2.pak`
  (AMP Collective's TagTool port), 717 package tags plus 75 base-game references. All numbers below come from this copy.
- MCC cache: `D:\SteamLibrary\steamapps\common\Halo The Master Chief Collection\haloreach\maps\cex_damnation.map`
  (read-only).
- No Xbox 360 Reach copy: `C:\X360\ISOs\Halo Reach\maps\` has only the disc maps. Penance was 360 DLC, not on this PC.

## Numbers (same probe, same method, every map in its Halo Online form)

"Pieces" = separately drawn parts (one part per material in each placed copy and in each cluster's own structure). The
kit profiler showed that one draw is one visible part (`tools\map-review\H3-LEVEL-BUILDING.md`). "Typical view" =
median over clusters of what the visibility table lets that cluster draw. Frustum culling then cuts this further.

| Map | Pieces, whole map | Pieces, typical view | Pieces, worst view | Triangles, whole map | Triangles, typical view | Share of map seen, typical |
|---|---|---|---|---|---|---|
| **Penance** | **2,263** | **1,626** | **2,247** | **649k** | **472k** | **72%** |
| Reactor (Halo Online original) | 3,207 | 3,196 | 3,207 | 993k | 992k | 100% |
| Battle Canyon | 2,543 | 1,216 | 2,469 | 534k | 369k | 69% |
| Reflection, main section 030 | 2,129 | 2,016 | 2,115 | 261k | 248k | 95% |
| Reflection, background section 000 | 2,737 | 2,737 | 2,737 | 693k | 693k | 100% |
| Sword Base | 4,162 | 3,251 | 4,155 | 713k | 563k | 79% |
| Breakneck | 4,690 | 4,628 | 4,663 | 749k | 746k | 100% |
| Icebox (s3d_turf) | 3,907 | 2,846 | 3,901 | 653k | 517k | 79% |
| Last Resort (stock) | 2,141 | 1,799 | 2,140 | 355k | 305k | 86% |
| High Ground (stock) | 1,665 | 1,386 | 1,644 | 352k | 314k | 89% |
| Guardian (stock) | 1,322 | 1,141 | 1,322 | 115k | 110k | 95% |
| Narrows (stock) | 1,232 | 1,041 | 1,232 | 109k | 97k | 89% |
| Valhalla (stock) | 673 | 480 | 673 | 170k | 148k | 87% |

Sky Bridge is not in the Halo Online base game, so it is missing above. Its figures from the earlier studies, which
count differently: 2,925 placed-copy pieces (Penance 1,873; stock 408–1,899), 796k triangles, 281 distinct shaders,
4.3 materials per placed copy. The installed Sky Bridge/Reactor builds ran 2,000–2,900 draws and 31–39 FPS at their
worst views. The PC-port fit was about 1,500 draws for about 42 FPS. Stock Last Resort measured 1,115 draws / 46 FPS
near spawn.

Penance structure:
- 1 BSP, 86 clusters, 148 portals (stock 15–49 / 41–132). The cave is finely divided, but visibility is still loose:
  a typical spot can see 46 of the 86 clusters.
- 806 placed copies of 434 distinct pieces, so most pieces are used once. Placed pieces: 1,873 pieces / 576k
  triangles. Structure: 390 pieces / 73k triangles (stock 12–46k).
- 2.3 materials per placed copy (stock 1.3–3.4; Sky Bridge 4.3). 92 distinct materials: 82 standard, 4 terrain,
  2 water, 2 hologram, plus the shared grey. Stock 43–112; Sky Bridge 281.
- Heaviest single pieces: `vines_2` in the main chamber (25,664 triangles, one copy), a red-spawn rock piece (11,258),
  `cave_rocks_dec001` (8,070). If triangles ever need cutting, the vines are the obvious first target.
- Triangles by area (copies / pieces / triangles): main chamber 243 / 438 / 194k; pit 119 / 328 / 73k; pump room
  112 / 223 / 72k; red spawn 55 / 209 / 70k; teleporter room 76 / 243 / 70k; blue spawn 88 / 220 / 43k; round hall
  22 / 73 / 27k; rock dressing 32 / 58 / 17k; light fixtures 59 / 81 / 9k.

## Sky and unseen areas

- Sky: one model, 13 pieces, 13k triangles (planet, clouds, aurora, stars, fog plane). Cheap, about the size of a
  stock sky.
- No backdrop layer. Unlike Battle Canyon (skybox towers, distant cliffs) and Reflection (a whole city section), every
  placed layer is part of the playable cave, so there is no unreachable scenery to strip. "Keep unseen areas cheap" has
  nothing to work on here, apart from checking the sky model's parts once it is in the game.

## Materials that will not map cleanly

- **Reach lighting models**: 70 of 82 standard shaders (95% of drawn pieces) use `cook_torrance_reach` (most) or
  `two_lobe_phong_reach`. Halo 3 has neither. ho2h3 falls back to diffuse-only with the brightness correction
  (`tools\ho2h3\Shaders.cs`), so the Covenant metal loses most of its shine. Battle Canyon (71 of 89) and Reflection
  (71 of 82) are the same, so this is the normal Reach-conversion loss, not something particular to Penance.
- No glass (Halo 3 has no glass group; Battle Canyon and Reflection have some). No foliage group, no distortion, no
  soft fade.
- Parallax: 2 shaders (elite drop-pod holoscreens, the hex grate). Halo 3 supports parallax.
- Pre-multiplied alpha: 1 shader (the hex grate). Check that the 360 Halo 3 shader template has this blend mode.
- Self-illumination: 51 shaders (Covenant glow strips). The option values used (simple, plasma, from diffuse, illum
  detail) exist in Halo 3.
- See-through: 16 shaders.
- Water: 2 shaders with Reach-only options (bank alpha "from shape texture alpha", "Reach compatibility: enabled detail
  repeat"). They need the nearest stock Halo 3 water. Water is a major feature here: the river and the waterfall
  (`cex_damnation_waterfall` scenery, its own `ca_damnation_waterfall_a` shader).
- Terrain (4) and hologram (2): option values within Halo 3's sets, except one hologram's self-illumination option 12
  ("plasma wide and sharp five change color"). Check that one against Halo 3's list.

## Effects, sounds, lights

- 140 effect placements of 16 effects: waterfall tops and sheets, foam, river foam, splashes, mist, cave fog, steam,
  coolant steam, pollen, drips (also green drips), a grunt barrel effect. Battle Canyon's `ca_beaver_dripping_point`
  and mist used plane emitters Halo 3 lacks, and the user chose to omit those (2026-11-03). Penance's drip and mist
  effects probably have the same problem. That decision is map-specific, so the user needs to make it again for Penance.
  The particle cost is fill rate, not draws.
- 115 sound placements, 20 looping sound types (waterfalls, pipes, Covenant hum). ho2h3 does not convert sounds yet
  (open item for every map).
- 148 decals (ho2h3 converts decals correctly on Icebox).
- 49 scenery placements, mostly Reach light helpers (`ca_temp_omni/spot_brite_*`), the waterfall and spawn markers.

## Gameplay objects

- Door with a switch: `damn_door` (machine) and `damn_switch` (control), Penance's own. They are not stock Halo 3. They
  need either conversion as map objects (ho2h3 has opt-in support, not yet tried on a device pair) or a stock Halo 3
  door substitute.
- Grav lifts: Penance's own `short_grav_lift` and `tall_grav_lift` crates (263 triangles each, using Sword Base's lift
  vapour shader). The stock Halo 3 lift is the first candidate. The Reach lift-value exception (2026-10-28) applies if
  the passages need it.
- Forge palette (from the MCC map, `.local\reference\reach-palettes\cex_damnation.json`): health station
  (`gadget_healthstation`) and health cabinet (`ff_cex_health_cabinet`), both removed by the 2026-11-22 rule. 7 armor
  abilities, which become stock Halo 3 equipment (2026-10-28 rule). 24 Reach weapons, mapped to stock Halo 3. Man
  cannons, teleporters, lights, toys, Reach structure blocks, and the Penance Forge platform `ff_damnation_platform`.

## Collision

Penance's structure collision is over Halo 3's limits, in the same class as Battle Canyon:

| | Penance | Battle Canyon | Halo 3 limit |
|---|---|---|---|
| Surfaces | 49,200 | 46,178 | 32,767 |
| Edges | 82,261 | 74,619 | 65,534 |
| Planes | 52,589 | 66,463 | 32,767 (the Halo Online copy overstates this: stock Valhalla shows 55,146 in the same form) |
| Vertices | 32,721 | 28,302 | 65,534 |
| 3D nodes / leaves | 141,537 / 71,200 | 166,843 / 80,846 | 24-bit (fits) |

- With ho2h3, `CollisionSimplify.cs` would have to cut the structure collision until it fits. Battle Canyon went from
  56,882 to 12,510 triangles (about 78% less). That was acceptable on open canyon terrain. In Penance's catwalks, stairs
  and railings it is the main gameplay-feel risk. The 2026-10-25 simplification rule is written for Battle Canyon, so
  Penance would need its own go-ahead.
- Largest placed-piece collision: 6,434 surfaces (fits). The placed-piece fall-through fix (2026-11-24) applies.
  Reflection still showed that Reach's sphere-only stair and ramp surfaces convert badly.
- Reflection's answer was collision from the official Halo 3 tool, built from Bungie's authoring (HREK -> Foundry ->
  H3EK), dropped into the ho2h3 map (`HO2H3_COLLISION_DONOR`, `tools\ho2h3\CollSwap.cs`). Penance has HREK source, so
  that route is open.

## Recommended pipeline

1. **ho2h3 for the map itself** (`tools\ho2h3`). Penance is in the package. Battle Canyon, Sword Base, Breakneck and
   Icebox all converted on the first run with this tool, and it carries Reach's lighting, decals, visibility and
   instance buckets.
2. **Collision from an official-tool build of the HREK source**, swapped in with CollSwap, as is now being done for
   Reflection (`tools\reflection-rebuild`). This first needs `levels\dlc\cex_damnation` (plus its shared dependencies)
   extracted from `HREK.7z` into `C:\Programming\GitHub\OpenH3M\.local\asset-kit-hrek\`. A plain ho2h3 build with
   simplified collision can come first as the quick look, if the user approves the simplification for Penance.
3. **Not ReachPort** (`tools\reach360-port`). It needs Penance's 360 DLC cache, which is not on this PC, and it was
   superseded by ho2h3 on 2026-11-22.
4. A full kit rebuild (geometry too, as Battle Canyon was in the end) is possible from the HREK source. Its only gain
   would be official-tool collision and lighting, and it costs a new lighting bake.

**User decisions, 2026-11-28:**
- Water: port Penance's own water (river, waterfall and their effects). If it proves too costly, deal with that later.
- Door: leave it permanently open. The door/switch pair needs no conversion or stock substitute.
- Collision: fix it the most proper way, to head off as many problems as possible. That means building the collision
  with the official Halo 3 tool from Certain Affinity's authoring in the HREK source (Foundry -> General-101 ASS ->
  H3EK `tool structure`), as for Reflection, and swapping it into the ho2h3 map with CollSwap. It does not mean
  simplifying the converted collision. Where Halo 3's limits still bite (for example 32,767 vertices per cluster
  section), the Reflection fix applies: decorative detail becomes render-only placed pieces, and the authored
  collision stays as it is.

**Conversion progress, 2026-11-28 (tools\penance-port, work in .local\penance):**
- HREK source extracted (cex_damnation plus 4,999 dependency tags over six rounds of `kit_deps.py`; kit folder now
  1.2 GB). Foundry import: 806 placed pieces, 1 structure, 148 portals, 11 water surfaces. The prepared H3 ASS cuts
  `vines_2` in two: its 76,968 indices overflow H3's 65,535 per-piece index buffer (render_geometry_import.cpp #502).
  56 + 35 grey stand-in shaders are under Penance's own names. `tool structure` succeeds; spawns are in the scenario.
- **The official tool's collision does not fit original Halo 3 either.** `tool structure` reports 53,676/32,767
  surfaces, 40,087/32,768 planes and 37,134/32,767 2D nodes, and imports the structure "in LARGE BSP format" (MCC only).
  The 360 conversion refuses it ("Large collision BSPs/Havok data need explicit conversion").
- The structure is one welded 73,965-face shell. Only 722 faces are loose detail, so moving detail into placed pieces
  cannot bring it under the limit. Cave rock (main_chamber2, main_chamber_wet, rock_beach_dark) is 36,550 faces (49%).
  The Covenant-built surfaces (metal, floor tile, plates) are about 35,000.
- Quick ho2h3 build for reference: `.local\penance\ho1\penance.map`. It dissolved the collision 49,200 -> 18,008
  triangles, and its rebuilt leaf -> cluster table disagrees with the source tree at 19% of sample points
  (hall-of-mirrors risk). Not packaged or run.

- Rock-only collision (user 2026-11-28): `prepare_h3_scene.py --simplify-collision-materials
  ca_damnation_main_chamber2,ca_damnation_main_chamber_wet,ca_damnation_rock_beach_dark,ca_damnation_invisible_rock
  --collision-ratio 0.25`: rock collision 37,180 -> 9,295 faces, 974 border vertices held. `tool structure` then
  builds the normal (small) format: 30,703/32,767 surfaces, 20,375 planes, 30,252/32,767 2D nodes.
  Donor `.local\penance\kit-out\zanzibar-p1.map` (kit_donor.sh). In `build.sh` the swap matched 74 of 76 materials by name;
  327 piece definitions take the kit collision; the leaf -> cluster check disagrees at 4 of 712,816 points.
- PC port: v1 crashed on load in the particle setup (guest 0x821546F8, emitter shape). Four effects use Reach's
  custom-points emitter shape (11), which Halo 3 lacks: waterfall_sheets_down_center, waterfall_sheets_down_center_sm,
  ca_damnation_mist_01, ca_damnation_coolant_steam (2 emitters). A diagnostic build without them loads, Slayer starts
  and the player spawns (`.local\penance\runs\diag1`, 3 captures inspected). Large parts of the view are not drawn:
  a black band across the top, and the weapon smears (stale frame), the hall-of-mirrors symptom. Not yet investigated.
  User decision needed on the four effects.

- 2026-11-29: the four custom-points emitters become Halo 3 line emitters (`custom_points_to_line.py`); v1 loads.
  Undrawn walls from the normal spawn: the collision swap pointed 39 of 148 portals past the plane list and 109 at the
  wrong plane (CollSwap looked portal planes up in the converted collision, not the source). Fixed in a private ho2h3
  copy (`.local\penance\ho2h3-src`); viscompare shows 0 differing portals; the spawn view now draws. Reported to the
  Reflection session for the shared copy.
- Speed (PC port, uncapped, 20 s per spot, same build and day; views = spawns in the heaviest-visibility clusters):
  | Build | View 1 | View 2 | View 3 |
  |---|---|---|---|
  | v2 (portal fix) | 30.8 FPS / 1,995 draws / 385k tris | 34.2 / 1,910 / 439k | 31.1 / 2,099 / 434k |
  | Experiment 3 (no effect scenery, no waterfall scenery, no water surfaces) | 44.8 / 1,623 / 385k | 46.5 / 1,575 / 437k | 46.3 / 1,685 / 432k |
  | Stock spawn views, same session: Last Resort 46.1 / 716 / 178k; Valhalla 43.3 / 1,387 / 285k | | | |
  The effects and water cost 12-15 FPS at the same triangles and about 400 fewer draws; without them Penance is at the
  stock level and above the user's low-40s bar.
- Split (same session, back to back): no effect scenery 45.2 / 46.4 / 46.3 FPS (1,640 / 1,574 / 1,679 draws); no water
  (surfaces and waterfall scenery hidden) 33.6 / 37.3 / 35.2 (2,014 / 1,902 / 2,080); full v2 35.4 / 39.9 / 36.7
  (1,992 / 1,901 / 2,096). **The effect scenery is the whole cost** (about 7-10 FPS and 350-420 draws per view); the
  water costs nothing measurable.
- Effect groups, one left out per build (same session; v2 in the same series 33.3 / 37.6 / 34.7 FPS, 1,996 / 1,901 /
  2,097 draws). FPS gain over v2 at views 1 / 2 / 3, and draws removed:
  | Left out | Placements | FPS gain | Draws removed |
  |---|---|---|---|
  | pollen_gas | 34 | +5.2 / +3.4 / +6.7 | 155-200 |
  | dripping_point (+ green) | 54 | +2.7 / +2.8 / +3.6 | 60-100 |
  | waterfall/river spray, foam, mist (9 types) | about 22 | +2.5 / +2.0 / +4.3 | 25-80 |
  | steam exhaust, cave fog, coolant steam, grunt barrel | about 28 | +0.8 / +0.7 / +1.7 | 10-30 |
  The gains add up to the whole-effects gain. All three views are inside Covenant rooms, where little of the cave's
  pollen and drips is in view, yet they still cost draws and frames: the effects appear to run (and draw) whether or not
  they can be seen.
- "Hide when unseen" (user 2026-11-29) attempts, all measured against v2 in the same series (35.4 / 39.9 / 36.6 FPS):
  - particle-system runtime flag 0x4000 (set by Halo 3's tool on every stock particle system, missing on all converted
    ones; `particle_runtime_flag.py`): 34.8 / 39.7 / 36.7 FPS. No change.
  - guerilla's "particles freeze when offscreen" (bit 0) on all 21 Penance particle systems: 35.1 / 39.9 / 36.9 FPS.
    No change.
  - Checked and the same as stock, so not the cause: the effects have no parts besides particles (no lights). The
    effect-scenery anchor model `fx\fx_anchor\fx_anchor` is a one-triangle invisible mesh with the same shader template
    as stock Halo 3's `fx\null_object\null_up` anchor. Stock maps attach ambient effects to scenery with that anchor.
  - Not established: which draws in a frame belong to the effects, and whether those effects are inside the view. The
    next step is a frame sample at a view (the PC port's draw sampler) to see what the extra ~2.5 draws per placed
    effect are.

Still open: the target slot, and which drip/mist effects (if any) to omit.

Original list of decisions to collect before building: target slot (the waterfall and river suggest a slot with stock water), the
door/switch handling, which drip/mist effects to omit, and collision simplification versus kit collision.

## Method and tools

Read-only probe (TagTool, in the scratchpad, not kept in the repo): opens the package or the Halo Online `tags.dat`
(`C:\Games\ElDewrito\maps\tags.dat`). It counts cluster and placed-piece parts and non-degenerate triangles from the
index buffers, follows zone set 0's cluster visibility table and the cluster mesh instance buckets for the per-view
loads, and decodes the shader options against the Halo Online `shaders\shader` definition. Counts are of the source
(Halo Online) data. A converted 360 build should come out close (ho2h3 keeps pieces one-to-one), but it was not built
or measured in the game.

## Staged 2026-11-29 (user: "Stage v2 and run")

Penance_20261129_v2 moved from .local\penance\keep to the game DLC folder for the user's own play test (the walk test
still open). Content ID (STFS header 0x32C): 10DC15CA624BCD2D7AB6F8FEFB872826EA441086. The keep folder is now empty.


## v3: effects dropped, water kept (user 2026-11-29)

All 16 effect scenery types left out (penance.cfg); water surfaces and waterfall scenery kept. Staged in the game DLC folder
in place of v2 (deleted). Content ID DBE8C154E8267ABC54FEC3B7DA804444A7397EEF. Loads and draws correctly. Uncapped PC port:
candidate 31.5 / 34.2 / 45.4 FPS (1,625 / 1,593 / 1,680 draws); installed copy 30.2 / 32.8 / 42.2 (1,636 / 1,592 / 1,673).
The earlier no-effects diagnostic measured 45.2 / 46.4 / 46.3 at the same draw counts; the gap at spots 1-2 is unexplained.


## v4: waterfall out, invisible-rock shell hidden (user 2026-11-29)

The wall beside the waterfall carries a second surface layer: ca_damnation_invisible_rock (constant colour, alpha blend, alpha 0 in
Reach), 0.03-0.5 units in front of rock_beach_dark (Blender layer survey of the source scene). It converts with the same template
and constants but showed on the wall. v4 zeroes the index count of its 13 render parts (11 cluster, 2 instance; materials 83, 139;
diag_nowater.py) so it no longer draws; its collision is untouched. Waterfall scenery also left out (only standing water stays).
Staged for the user's own drive, not yet seen in game. Content ID 7B47E2526C9AC55BAA93AD65E9FF025FAC276D36.


## v5: wall fixes traced in the shader data (2026-11-29)

v4's hidden invisible-rock shell was not the cause (user saw no change); v5 draws it again as converted.
- Water running down the rock: ca_damnation_main_chamber_wet (terrain, 16,271 faces). Material 1's detail bump is ca_damnation_water_n,
  scrolled by one TranslationY function (period 3 s; routing register 105 <- texture transform 9). Same in the Reach source.
  Fixed: detail bump -> ca_damnation_rock_detail_n, routing emptied (tools\penance-port\fix_shaders.sh).
- Polygonal blackness: lichen and rock decals (75 + 14 placements, 53 on the waterfall wall). Their Reach template is not in the
  package; ho2h3 rebuilt the constants one slot off (bump_map 1,1,1,1 / u_tiles 0 / v_tiles 1,1,0,0). Stock decals of the same
  template (Valhalla granite/rock) read 1,1,0,0 / 1 / 1; written by fix_shaders.sh. Upstream ho2h3 fix belongs to its owner.
- Canyon mist (the other animated rock-area shader) is four distant sky wisps, not the wall.
v5 content ID F3CBF553463B4D0ADF9072211590C523D37027FF. Not yet seen in game.


## v6 (2026-11-29)

v5 crashed on load: emptying the wet rock's routing block left the passes reading entry 0 through a null block. v6 keeps routing and
sets the scroll period to 1e9 s; preview is MCC's HREACHMP_PENANCELARGE. Loads on the PC port (43.6 / 46.2 / 46.5 FPS at the wall
points, no fault). Staged in place of v5. Content ID 8BC00FCC138D2752CD5DBC3A5177D03B3EF4BAB7. The black faceted rock is STILL there
(runs\wall_v6\shot_170000ms.png): the decal constants were wrong but were not its cause, or not all of it.


## v8 (2026-11-29): root causes of the black rock and the missing water, traced in the map data

- Black faceted rock: Reach lights the cave rock (main_chamber2 / main_chamber_wet, 34,633 faces in 26 clusters) per vertex.
  Those parts carry PerVertexLightmapPart and their vertices have no lightmap texcoords; Halo 3 sampled the lightmap with texcoords
  read past the end of the buffer. No stock Halo 3 map lights a cluster per vertex, and clearing the cluster's lightmap image so the
  per-vertex buffer would be used changed nothing (test t2). v8 = 'flat': every such vertex gets one real lightmap texcoord
  borrowed from the nearest lightmapped vertex (private ho2h3 copy, ClusterLighting.cs). Facets gone; rock too dark, with
  brightness steps between clusters. Next: bake the per-vertex colours into lightmap texels (TagTool has both encoders).
- Water: the converter dropped all 10 TesselatedWaterParameters buffers and read the water vertex buffers at the wrong stride.
  Rebuilt in the 360 layout (WaterTriangleIndices 12 bytes/triangle, parameters 36 bytes/vertex; WaterStreams.cs). Halo 3's water
  draw (sub_824631C0) binds mesh slot 1 unconditionally: removing it crashed test t1. Pools (z -4.45, x -17..1, y -7..11) use the
  stock Valhalla water shader for now; the canyon water (z 1.92) keeps its converted Reach shader.
- v6/v7's decal constants and wet-layer settings stay. v8 content ID 40DB5FF5ACEDDF16F4625E55F1B312461C922ECE; loads, no fault in three runs.


## v9 (2026-11-29)

As v8, with both water surfaces on their converted Reach shaders (user: Reach's own water, not a stock substitute). Staged at the
user's instruction before I had seen the pool (the pool area is a kill zone: a player placed at its edge dies within 5 s; runs w2-w3).
Loads, no fault in two runs. Content ID B8A659EEDD097925AC9E21A8523A27B95D7766CC.


## v10 (2026-11-29): Reach water translated for Halo 3's water program; Reach rock lighting baked into the lightmap

User: "dig deep and not give me a partial conversion" (water still opaque in v9); "Carry Reach's lighting" (rock).
All converter changes are in the private copy `.local\penance\ho2h3-src` (built to `ho2h3-bin-fix`); tools\ho2h3 is not edited here.

Water (ReachWater.cs, WaterStreams.cs; source read side by side: HaloShaderGenerator water_shading.fx = Halo 3,
water_shading_reach.fx = Reach, in the earlier workspace's Powerhouse shader folder):
- v9 was opaque because Reach's numbers were copied into Halo 3's different formulas. Halo 3 fades refraction linearly to zero
  AT refraction_extinct_distance (20 units; the walkways are about that far), Reach stays clear to that distance then falls 1/d.
  Halo 3's slope_range was 0 (no ripples; Reach uses slope_scaler), and Halo 3 multiplies the water colour by the lightmap value
  (dark in the cave) where Reach uses 1 + it.
- Translation: murkiness x ln 2, depth-dominant ratio 1, extinct distance x 16/3 (least-squares fit), slope_range = 2 x slope_scaler,
  wave heights 1 / mean shape red, fresnel coefficient = Reach's value at straight-down viewing (0), reflection coefficient x 256 x
  mean-fresnel ratio (0.0933), watercolour coefficient x 1.348 (1 + mean lightmap on the pool) with the water's lightmap texcoords
  pointed at a white texel. Template: Longshore's `_0_1_1_1_2_0_1_3` (painted edge transparency), cfg `template` line.
- Not convertible by values (Halo 3 water program has no input): the fresnel CURVE (Halo 3 rises to full reflection at grazing
  angles; Reach peaks at 8%), normal_variation_tweak, foam_coefficient / foam_cut, the 0.945 shape-alpha (Halo 3 paint reads the
  colour texture's alpha = 1), mip floor of the wave arrays. Exact parity needs Reach's water pixel program compiled for the 360
  (Xbox 360 SDK fxc and the Powerhouse shader toolchain exist; no water program has been compiled with it yet).
- The canyon water outside (skybox_water) is translated the same way but still on the construct template (no paint / foam variant
  with a pure colour exists in stock): not reviewed.
- The pool area is a kill zone; shots are taken from the walkway spawn (-10.0, -1.2, 0.6) with the camera pitched down after the
  benchmark completes (tools\penance-port\shots.sh; stick input is ignored while the benchmark holds the view).

Rock (LightmapBake.cs): the per-vertex lighting of 34,633 faces in 26 clusters is written into the lightmap as one 4x4 texel block
per triangle in a strip under the atlas (1792x1792 -> 1792x2104, +5.3 MB; 211 texcoord buffers rescaled; 80,592 vertices added by
un-sharing). Per-vertex colours 2-5 are the same SH coefficients the lightmap images 0-3 hold, colour 1 the intensity image
(TagTool VmfConversion / ReachLightmapConverter). The strip is compressed by TagTool's LightmapCompressor on the atlas's own scales.
Result (runs\v10\shot_170000ms.png, kept as .local\penance\v10_rock_wall.png): teal-lit textured rock, no facets, no cluster steps.

Brightness: exposure, its range and the auto-brightness target each +0.6 stop (x1.5) in the map's camera settings (fix_shaders.sh).

Staged as Penance_20261129_v10, content ID EC2351461347D1EFC97FA280B46A6109926CECBB. Loads; six shots inspected, no fault.

Replaced 2026-12-11 by Penance_20261210_v1, content ID 3793DF93B01D2D783149E009EC35E341FDA4CB05 (v10 deleted at once). Rebuilt and staged 2026-12-11 (user 2026-12-10 "Yes, rebuild them", after Installation 08's piece fixes): the same build with the four general ho2h3 fixes of 2026-12-05/10 (tools\ho2h3\README.md: ambient PRT packing, exact +1 vector components, DXT1 bump maps re-encoded as DXN by bump slot, Reach self-illumination); 31 bump textures re-encoded. Patched into the private converter copy `.local\penance\ho2h3-src` (originals in its `pre-20261210` folder), rebuilt to `ho2h3-bin-fix`. Of the three spots only the first lined up (the second faced another way, the third is a kill zone); the rerun with new spots was cancelled by the user. Checked on the PC port against the previous installed copy from three fixed camera spots (`C:\Programming\GitHub\OpenH3M\.local\rebuild-20261210\pen-sbs.png`, left old, right new): loads, same views, no fault seen; surface relief shows slightly more. No walk tests rerun and not tested on the Xbox 360 (user 2026-12-11: "I'd say we're good. No further runs needed").

## Glass check (2026-12-01)
Penance has no Reach glass of the rmgl kind: its build log shows no frosted side_hall_glass03 substitute; its glass pieces
(cov glass tiles, strips, tubes) are ordinary shaders converted as before. The shared converter's new glass conversion
(tools\ho2h3\README.md Glass) therefore changes nothing here. Not rebuilt.
