# Awash (Halo 2 Anniversary Forge map) -> original Xbox 360 Halo 3 — prototype (2026-12-01)

**Installed 2026-12-03**: Awash_20261203_v5, content ID 0F947858B0952D41B2D14F733359B5BD6C4C2646, map ID 1762,
in C:\X360\OpenH3M\content\0000000000000000\4D5307E6\00000002 (the only copy; no rollback kept). Installed copy run in place
(PC port, Forge): loads, player and spawns on the glowing grid, pieces lit and blended. v20 replaced v19 (deleted) for the
preview picture only: a `--nohud` capture from the grid (user: "it needs a proper thumbnail prior to testing"; Awash's own
MCC picture is inside MCC's packed UI archives, not reusable as a file). Test build halo3mp.exe with the spawn benchmark
(points .local\awash\thumb\points.txt, view 3 kept as .local\awash\preview.png); the port writes the pictures next to
the points copy in C:\X360\ISOs\H3M\.local\OpenH3M-source\.local\map-benchmarks\speed-review. Seen in the map list: `.local\awash\light-tests\v20-thumbnail-map-list.png`.
**Restaged 2026-12-05** for a new menu picture only (user: "ensure none of these maps have the grid in the thumbnail"):
Awash_20261205_v1, content ID 1C82EA1B0F241AA7A518C2FE1C7B14521AD53635, map ID 1762, replacing Awash_20261203_v5
(deleted); its map file is byte-identical to v5's. The picture is a --nohud capture from 0.5 units inside the grid's edge
(+/-17.55 at z -44.4) looking out over the water, with no grid in frame (.local\awash\preview.png, camera points
.local\awash\thumb\points-edge.txt). Seen in the map list and lobby from the installed copy
(.local\void-halo\evidence\thumbnails-installed.png). The v5 notes below describe the map itself, which is unchanged.
Not tested on the Xbox 360.
**Rebuild of 2026-12-22** (user, from a Forge World screenshot of Cyanic over the Coastline channel):
- *Sunken island* (`sandbar.py`, `sandbar_terrain.py`): Forge World's underwater land bridge as fixed level geometry (instance
  `awash_sandbar`, 9,222 triangles, not forgeable), three times as large as Reach's (user), texture scale unchanged. Heights
  are Reach's own terrain (forge_halo collision), water planes matched (Reach 2.1955 = Awash -45.438), top 0.15 units deep;
  it slopes to the sea floor all round. Offset from Reach (0, -163, -47.6335), also Cyanic's `--offset`. Light: draft bake.
  Lit per vertex (per pixel it got about three pixels of the ocean-sized light map). Awash's bake is about eight times dimmer
  than the light Forge pieces take from the sky (haze hides it on the far islands), so the sand came out near black with
  either shader; `vertex_light_gain.py` (converter) raises the light on this one mesh.
- *Ocean* (`sandbar.py` level(), ocean()): Awash never had real water before this build. H3EK builds a water surface only when
  the material's name starts with an apostrophe (as Beaver Creek's does); without it the ocean was an ordinary see-through
  surface that covered nothing (dry sand, far mountains' undersides drawn over the sea; `reconstructed_water_buffers` 0,
  now 2). The rest is tuning of Last Resort's shader for shallow water under Awash's dim bake: plain white shore mask, no
  wave height (ripples stay), clearer water, brighter teal, more sky reflection (sunspot_cut).
- *Gray pieces* (`slate.py`, `regray.py`): user "near-white gray", as Halo 4's Impact. Halo 4 stores the UNSC panel maps
  tan and grays them outside the texture (material tint, light); the Halo 3 material has neither, so the color maps
  themselves are desaturated and brightened. Hazard yellow, the pipes' red paint, dark seams and decals keep theirs.
  If make_pieces.py stops halfway its color maps are left tan: run `regray.py awash`. AWASH_KEEP_TEXTURES=1 builds pieces without touching them.
- *Reach-sized pieces* (`fit_pieces.py`, pieces-fw.txt): Halo 4's two tunnels, teleporter frame and arena window differ in
  size from Reach's and stuck out through Cyanic's roofs and walls; `*_fw` copies have Reach's dimensions.
- *More Reach sizes* (user: Cyanic's pieces "still wonky"): `fi_arena_wall_fw` (Halo 4's is 0.2 short of Reach's 12: two of them
  left a slit open to the sea) and `fi_plat_y_cross_fw` (pointed end 0.5 too long). New pieces need forge_names.py plus
  `tool strings levels\test\awash\strings`, or the build stops on missing names. Installed Spartan.exe has no snap points for `*_fw`.
- *Window glass* (`window_glass.py`, make_pieces.py): the panes had been built as solid rock material. Now Forge World's own
  Coliseum glass (forge_halo_forerunner_glass: its opacity picture with the Forerunner lines, its reflection tint
  131,185,255) painted into one bitmap on Sandtrap's Elephant glass (alpha blended, template _0_1_0_0_5_2_0_3_0_0). A lookalike:
  Reach's shader itself does not run in Halo 3. Used for all four window pieces (user), incl. the wall windows, whose Reach glass
  is another one (for_forge_glass, horizontal lines). Tried and dropped: the Warthog's additive glass (its sheet drew
  machinery on the pane; with a black base it was invisible).
- *Teleporters*: the two-way row is the headless `teleporter_2way_headless` (user).
- Staged: Awash_20261222_v3, content ID C905CEC0B0BA102C8179B85E0AD0D687BEB61BC2, replacing v1 and v2 (deleted), with Cyanic
  reconverted (usermap3D8CF695688176520, sha256 b4ddb587...; FORGE-VARIANTS.md). Seen in game before staging: slit closed, glass,
  antennas upright, and 12 of 12 walked teleporter trips over all four pads. `.local\awash\window-glass-v3.png`. Not run on an Xbox 360.
- *Menu* (`forge_palette.py`): Impacted's: 99 building pieces, the six `_fw` copies (the Halo 4-sized teleporter frame and arena window left out to make room), Impact's structures, Awash's natural
  pieces; stock scenery cut to fusion coil, propane tank, gravity lift, man cannon, traffic cone. 256 rows, the most a map holds: Impact's 24
  small props and two door jambs are left out. Budget 10,000, up to 64 of each building piece.

**Restaged 2026-12-11** for the fade-out fix: Awash_20261211_v1, content ID 85FAE716A2EAA0803E58BA1AE9FE330D7E41F1ED, replacing Awash_20261205_v1 (deleted). Every piece model had sand_block_flat's radius 0.752, so the tool made every piece disappear 60 units away (begin fade 45.13); tools\awash-port\fix_model_radius.py set each of the 137 models' radius from its render model (the grid now disappears at 1,986 units, large rocks at 206). Otherwise identical: 3,063 bytes of the map differ. Loads into Forge from the installed copy (.local\awash\v1211-installed).

User 2026-12-01: "See about converting one of the base H2A forge maps as a H3 360 forge map. Just see what you can get
started as a prototype." Then: "Switches and stuff can be out. New scenery is my goal." Expect polycounts, textures and
the overall budget to need cutting.

Source: Halo 2 Anniversary MP Editing Kit (`Z:\SteamLibrary\steamapps\common\H2AMPEK`, read only). Awash is
`levels\sway\ca_forge_skybox03` (ocean, islands, foam, treeline; skybox01/02 are the other two H2A Forge maps). Kit parts
extracted into `C:\Programming\GitHub\OpenH3M\.local\h2a\kit` (tool, ManagedBlam, shaders, globals, Forge objects, the
three Forge levels; ~1.5 GB). Work folder `.local\awash`; H3EK folder `levels\test\awash`.

## Route (official tools only; Reflection rebuild's route)
1. `launch.py import_h2a.py -- objects` — unchanged Foundry 1.9.19 imports the scenario (H2A project, corinth).
2. `launch.py prepare_h3_scene.py` — one Halo 3 ASS: vista sky shell = structure; ocean surface and the floor under it in
   the structure (water only builds there; floor collision-only, ocean casts no shadow); a render-only sea floor 20 units
   down (H3 water shows what is under it: without it the ocean showed a stale frame); every vista piece an instance.
   Seams, H2A water volume, soft ceiling and bsp01's inner sky box left out.
3. `make_shaders.py` — Awash textures (H2A `tool export-bitmap-tga`) reduced, `tool bitmaps`; shaders are copies of stock
   Last Resort sky shaders (terrain_islands, trees_palms, clouds_puffy, island_water_edges) with Awash's textures; the
   ocean is stock `zanzibar_water_awesome`.
4. `kit_structure.py` (tool structure), `gameplay.py` (multiplayer, Awash sky, 8 starts + 16 respawns in a ring at the
   origin — H2A keeps Forge-map spawns in the map variant; PROTOTYPE: Last Resort camera/haze/object-lighting settings),
   `make_sky.py` + `sky_lights.py` (Awash's own sky model via `export_object.py`; PROTOTYPE: Last Resort's sky lights).
5. `bake.py levels\test\awash\awash awash draft --blob 151` (the blob must be a number).
6. `forge_palette.py` — Last Resort's stock Forge lists and budget authored in the scenario, plus converted H2A scenery.
7. `build.sh <package>` — kit build, 360 conversion (zanzibar slot, map ID 1762), payload, previews, LIVE package in
   `.local\awash-kit`. Converter change: `water_materials.py` maps the stock Last Resort ocean template onto itself for any
   source (it was tied to `--stock-forge-palette`).

## H2A scenery as Halo 3 Forge objects (proven with "Terrain Hill, Large")
`launch.py export_object.py -- <H2A .model> levels\test\awash\objects\<name> <name>` (Foundry import with collision and
physics -> render/collision/physics JMS), then `make_hill.py`: textures reduced, H2A's three-layer blended terrain as a
copy of stock `zan_beach_blend.shader_terrain` (layers dirt/gravel/grass with H2A's tiling; H2A's 4096 macro normal map has
no Halo 3 slot and is dropped), `tool render <dir> draft` / `collision` / `physics`, model + crate copied from stock
Sandbox `sand_block_flat`. Seen in game in v5 (shape right; shaded side very dark; grass layer not visible yet).

## All 37 natural pieces (2026-12-01, v6, not staged)
`pieces.txt` (37 H2A models) -> `export_object.py -- --list` (one Blender session; render capped at 6,000 triangles and
collision at 1,500 faces by Blender Decimate; physics pieces rebuilt as convex hulls, thin plates thickened) ->
`material_inventory.py` -> `make_pieces.py` (shared 512 textures; terrain / foliage / rock templates) -> `forge_palette.py`
(58 scenery entries, 9 pieces placed in a ring). Converter: 16 MiB staging allowance for awash.map (Sky Bridge's).
Collision first overran the 360 tag-data space (23 MB; cliffs 3 MB each); capped it is 5.4 MB. Package 84 MB.
In game (v6): boulder, spire, sea stack, hill, oak and palm show; cliff, flat and arch do not (cliffs/flats carry no physics:
Halo 3's tool refused their H2A physics sets). Stock Sandbox pieces measure 586-1,448 strip indices; ours: boulder 1,031,
sea stack 9,413, palm 12,766, hill 28,929.

## Optimised (user 2026-12-01: "about 1/3 their current count"; v8, not staged)
Render triangles cut to a third for every piece above 1,000 (terrain 6,000 -> 2,000, sea stacks 5,908 -> 1,969, palms
6,000 -> 2,000, oak 3,691 -> 1,230, arch 3,662 -> 1,221, spires 2,632 / 1,688 -> 877 / 563); boulders, small trees and the
grass patch were already below 1,000 and are unchanged. Seam vertices are welded before decimating (v7 opened cracks
without it), and H2A's own shading normals are copied back from the untouched mesh after decimating (Blender Data
Transfer, custom normals; v8 shaded every triangle flat, user: "Those normals look terrible"). v9 checked in game: smooth. Collision capped at 500 faces; physics sets above 400 faces replaced by convex blocks (3 x 3 for terrain, 2 x 2
for large rocks), which also gives the cliffs and flats physics. Pieces' collision 5.4 -> 2.5 MB, render tags 35.7 ->
18.7 MB; package 82 MB. In game: no cracks; terrain pieces still very dark (H2A's dirt/gravel textures are dark and H2A's
material has no brightening value to carry over). Four rock normal maps are not in the kit (colour only).

## Colours and terrain shading (user 2026-12-02: fix the dark terrain; Awash_20261202_v3, not staged)
- The H2A kit's `tool export-bitmap-tga` writes colour maps linear (H2A stores them gamma-encoded): hill macro colour raw
  DXT1 median 99, TGA 32 = 255 x (99/255)^2.2. Every converted colour map was ~3x too dark (pieces, level shell, sky).
  `h2a_tex.py` re-encodes them (resized in linear light); normal and blend maps export unchanged. v10: rocks, trees and sky
  show their real colours.
- H2A terrain albedo = blended layers x macro colour x 4.59 (`srf_pbr_ca_terrain.fx`, from H2AEK.7z
  `data\shaders\material_shaders\materials`). Halo 3's terrain shader (`.shader_terrain`) and the diffuse-only standard
  shader (Last Resort `terrain_islands`, three_detail_blend) both render these movable pieces black (v10, v11; slot tests:
  macro-only base still black; the same pieces with the rock shader lit); no stock Halo 3 object uses either. Terrain pieces
  now use the rocks' object shader (`beach_rock_rough`: base x detail x 4.59): base = H2A macro colour, detail = the piece's
  main ground layer (from the blend map), bump = macro normal + that layer's normal. The H2A layer blend has no slot (lost).
- v3 in game: terrain pieces textured and lit where they face the sun; up-facing tops and far sides stay near black (flat
  top ~5% brightness), as do the rocks' shaded sides. Suspected: almost no ambient/fill light on objects over the ocean
  (low sun; object lighting comes from the lightmapped surface below, and Awash has only a collision-only floor under the
  water). Not yet tested.

## Object fill light (user 2026-12-02 "Yes, try it", then "you're not done debugging the light itself"; Awash_20261202_v15)
**Cause found:** Forge objects on Awash take their light from the sky render model's `default lightprobe`, and ours was
the generic placeholder `tool render` writes into every render model (0.895, -1.085, 0, -1.085, 1.681, 0, -0.971:
stronger directional than ambient, so one side lit and every other side black, the same in every build). Copying Last
Resort's default lightprobe with its sky lights (`sky_lights.py`, both from the same stock sky) lit the pieces and the stock
crate on every side at once (v14; `.local\awash\light-tests\default-lightprobe-before-after.png`). The game's strings
(`halo3_tag_test.exe`: render_model fields `sky lights`, `default lightprobe r/g/b`) led to it. Shared note:
tools\map-review\H3-LEVEL-BUILDING.md, Q12.

How it was narrowed down (PC port, one change at a time):
- Not the textures: terrain albedo from the actual textures is 0.17 (flat) to 0.29 (cliff) linear.
- Not the pieces: a stock Halo 3 crate (crate_packing_giant_mp, kept in the test ring as a reference) behaved the same.
- Not the bake: objects looked identical with Last Resort's sun, with no sun or sky at all, and with Valhalla's sun from the
  opposite side, while the bake visibly changed. Also unchanged: a rendered, lightmapped floor under the ocean (tried, then
  reverted to collision-only), the water moved under the floor (user expected water not to be it), objects raised above
  the floor. The bake's structure checksum matches the structure (320276482 both).
- Not "outside the level": the structure's collision tree (16 nodes, 8 planes: water, floor, a box -547..+887 and +-2800)
  puts the open air above the water in its one region.
- Bug found on the way: `tool render` also wipes the sky lights (0 of 200), so a bake after a sky rebuild had no sun or sky;
  make_sky.py now re-runs sky_lights.py. `tool render-sky` generates neither for this sky (and turned the clouds pink).
- Pieces and sky now built with `tool render ... final` (draft skips PRT, Halo 3's per-model ambient occlusion).
- Elongation (same kit-and-converter route) and Void (built by tools\ho2h3 from ElDewrito data, a different route) were
  the comparisons; the user noted Awash is Void with water.
Still open: whether objects here should be sampling the bake (shade under other objects) and fall back to the default
lightprobe because that lookup fails, or whether outdoor objects use it anyway. On an open ocean the difference is only
shade cast by other pieces. Awash's own default lightprobe can be computed from its own sky lights once its sun is
translated: stock skies' default lightprobe is the SH projection of their sky lights (sun included) with x and y negated
and DC/L2 about 1.2-1.3x (Last Resort, Valhalla).

## Forge grid, spawns, terrain blending (Awash_20261202_v19; user 2026-12-02: "Lay down one of the grids like Forge World has. Place all the spawns there. Lighting/haze is fine as is. Can blending on terrain pieces be fixed?"; not staged)
- Grid: H2A's own `fw_gadgets\fw_grid` (35.1 x 35.1 units, one quad), converted like the natural pieces (pieces.txt,
  make_pieces.py kind 'grid'). H2A draws Forge World's grid texture (`ff_grid_object`) as the mask of a glowing overlay with
  animated noise (H2A's own mp_koth bitmaps, not Halo 3's). v18 made it an opaque grey floor; user: "Reach's glows blue".
  v19: stock Halo 3 Sandbox glowing grid shader (sandbox_grid.shader_halogram: plasma self-illumination, blue; donor
  sandbox.map) with Forge World's grid alpha as its mask: a see-through blue glowing grid. Sandbox's own `grid` object is not
  an equivalent (the 120-unit cage around that map). The converter freezes the halogram's animation (no shimmer), as for
  every halogram it converts. Placed at the centre, top at -44.4 (1 unit above the water), as a scenario crate
  (forge_palette.py). `.local\awash\light-tests\v19-glowing-grid.png`.
- Spawns: all 8 starting points and 16 respawn points on the grid (gameplay.py, z -44.3); unchanged rings of 4 and 8/12.
- Every piece now holds still: the tool gave H2A's physics a free-moving body, so pieces fell (the grid dropped into the
  sea with the player); motion type set to fixed as stock sand_block_flat.
- Every piece's crate bounding radius set from its render model (it was 0, copied from sand_block_flat): the grid vanished
  whenever its centre left the screen. Grid 24.8, large cliff 13.4, small rock 0.9.
- Terrain blending: Halo 3's two-layer blend (detail_blend = 4.59 x base x lerp(detail, detail2, base alpha), H2A's own
  formula with two of its three layers) on the rock material, with the option set of a stock object that uses it (Ghost
  Town wooden_door: detail_blend, detail bump, specular mask from diffuse, material model 2), so the template is one the
  disc compiled for objects (the converter found it). Base = H2A macro colour with the mix of the two main layers in its
  alpha; the two main layers tiled as H2A does. Kept share of H2A's mix: cliff 77%, flat 80%, hill 76% (the third layer is
  dropped; before, one layer only, 39-53%). The grass patch stays single-layer: two of its layer textures are not in the
  H2A kit. Why the earlier terrain shaders rendered black: their templates come from level-only stock uses (Last Resort's
  islands, terrain shaders), which most likely lack the object drawing path (not proven).
- Seen in game (v18, `.local\awash\light-tests\v18-grid-blend.png`, `v18-hill-blend.png`): grid visible all round with the
  checker, player and spawn markers on it; hill shows dirt and grass patches.

## H2A structure pieces: remodel check (user 2026-12-02: "My concern remains in the fact that they're remodels ... use the dish base and get me poly counts")
H2A's ~130 `fw_stone_*` structure pieces are Forge World's set remodelled (about 94 have a Forge World counterpart). The
dish, same footprint in all three (about 5.9 x 11.8 units), counted from each kit's own tags with its own ManagedBlam
(TagEdit compiled against HREK's and H4EK's ManagedBlam, minimal kit copies in .localorge-compare; H2A through
export_object.py):
- Reach Forge World `objects\levelsorgef_dish`: 3,300 triangles (6,563 strip indices, 4,327 vertices, 11 materials).
- Halo 4 Forge Island `levels\dlc\dlc_forge_island\objectsi_unsc_c_dish`: 4,796 triangles (triangle list, 5,964
  vertices, 4 materials).
- H2A Awash `fw_stone_dish`: 11,248 triangles (3 materials), collision 889 faces.
Test exports of other H2A pieces: 2x2 ramp 7,649 triangles, double room 26,228. User chose Halo 4's set (below); the H2A test exports were removed.

## Halo 4 Forge Island building pieces (user 2026-12-02: "Halo 4's"; Awash_20261202_v26, installed)
The 99 Forge Island building pieces with a Forge World counterpart (`fi_unsc_c_*` in H4EK levels\dlc\dlc_forge_island\objects
and orge; left out: man cannons, gravity lift, artifact base, the door), converted through the same route as the natural
pieces with the kit as a setting: `AWASH_KIT=.localorge-compare\H4EK` (a minimal H4EK copy: bin, project files, the pieces'
tags and their 12 materials and textures, extracted from H4EK.7z) for export_object.py, material_inventory.py and
make_pieces.py; pieces-fi.txt lists them. Buildings keep their collision and physics whole (`AWASH_COLLISION_MAX=3000`,
`AWASH_PHYSICS_SIMPLE=3000`; the rock caps reshaped walkable faces and filled hollow rooms). About 145,000 render triangles in
all, the largest the tall tower (6,200).
- Materials: the rock template with colour + normal map; flat bump detail (the stock rock's tiled bump stamped a stone
  pattern on the panels); cut-out grates and alpha decals on the alpha-tested foliage template; frosted glass as an opaque
  frosted panel; colour-change panels at their base colour; fi_invalid (6 triangles on the tower) and two kit-absent
  materials mapped to Forge Island's own panel, light-fixture and tile materials. One window normal map is not in the kit.
- Colour: H4EK's TGA export equals the stored data (fw_unsc_c_bigpanel_diffuse: TGA and raw DDS both median 125), unlike
  the H2A kit's; H4 colour maps are used as exported (re-encoding them washed the panels out).
  **Correction (2026-12-04, Impacted):** that holds only for H4 bitmaps stored linear. Bitmaps stored gamma-encoded
  ("xRGB") are decoded to linear by the TGA export as in the H2A kit (container_diff: stored 26, TGA 3); make_pieces.py now
  takes those from `tool export-bitmap-dds` when the level has a bitmap-curves.json (tools\impact-port\materials.py).
  Awash has none yet, so its Forge Island pieces' gamma-stored maps (decals, tiles_006, smallpipes2, grate_square) are
  still the too-dark decodes.
- Forge menus: after the stock entries of the teleporter menu (64, full) and the goal menu (47). Names: forge_names.py
  reads each piece's display name from its source game's own Forge menu and English string list (H2A Awash scenario and
  ui\stringsorge; H4 dlc_forge_island scenario and ui\stringsorge; the grid as H2A ff_grid "Grid"), writes
  data\levels\test\awash\strings\awash_forge.txt, `tool strings` builds it, and the scenario's custom object names point
  at it (gameplay.py). Converter (shared, narrow): scenario_forge.py publishes authored labels for Awash as for Battle Canyon,
  build_scenario_checkpoint.py accepts Custom Object Name Strings as source-only. 144 English labels published, none
  derived. Before this every converted piece showed a blank name.
- Checked in the PC port: pieces render with H4's panels (light-tests v24-room-double-inside.png); dropped onto the 5x5
  platform, into the double room and onto the covered bunker the player stands on each (collision holds despite the tool's
  "ambiguous connections" reports; v22-walk-test.png); teleporter and goal menus list the pieces by name
  (v25-teleporter-menu-names.png, v26-goal-menu-names.png); the installed copy loads in Forge. Not checked: placing every
  piece, the 360. Test placements: 12 pieces in a ring 48 units out.

## Water and kill volumes (user 2026-12-02/03: "Why am I able to stand on nothing?"; "not kill the player until they are neck deep in the water. That way forging in water can be part of the fun"; Awash_20261203_v2, installed)
- H2A keeps a collision-only floor 0.1 under the water surface inside six kill volumes (ca_forge_skybox03_triggers.scenario,
  all named "kill": four walls, a ceiling, the ocean). The prototype took neither the triggers nor the ocean's render-only
  flag, so players walked on the water everywhere.
- Now: the six volumes in the Halo 3 scenario (gameplay.py; trigger volumes + scenario kill triggers, H2A positions and
  sizes); the ocean's top lowered so the kill comes at neck depth: Halo 3 tests the biped's object position, 0.44 above the
  feet (measured), so the top is 0.11 under the surface (neck 0.55 above the feet). The floor under the water moved down to
  the sea floor (20 units) and the ocean surface is render-only (as in H2A), so players sink into the water.
- Checked with the PC port's position log (map track): walking off the grid edge the body sinks (-44.1, -44.6, -45.4) and
  the player dies at the next reading, when the neck reaches the water line (before the adjustment, with the top 0.55
  under, the player lasted until the head was under).
- **Correction to the object fill light notes above:** kit_structure.py imported the ASS from the kit's data folder, but
  prepare_h3_scene.py writes it to .local\awash; nothing copied it, so every structure rebuild from 2026-12-01 evening to
  2026-12-03 re-imported the 2026-12-01 ASS. The 2026-12-02 tests of a lit floor and of moving the water under the floor
  therefore never reached the game, and their "no change" results say nothing. The default lightprobe finding stands (it
  changed the objects at once with the structure untouched). kit_structure.py now copies the ASS first.
- Sky seams (user 2026-12-03: "skybox has a lot of seams as well"): the hard-edged rectangles and bands near the horizon are
  the 12 vista cloud cards. H2A draws them with srf_ca_color_warp_vertmask: a tiled, drifting cloud texture masked by the
  cards' vertex colours, which fades their edges. The Halo 3 copy (Last Resort's clouds_puffy) ignores vertex colour, so each
  card shows its full rectangle (`.local\awash\light-tests\v20261203-installed-sky-seams.png`). User: "Remove the cloud
  cards": prepare_h3_scene.py leaves out every vista_clouds* object (Awash_20261203_v3, installed). The sky is now the dome's
  own clouds with no rectangles (v20261203-v3-no-cloud-cards.png, v20261203-v3-sky-around.png). Still visible: a faint
  curved line above the islands, likely the sky dome's lower rim; not investigated.

## Clean release layout (user 2026-12-03: "Needs a clean version with just the grid deployed, and a fresh thumbnail";
"Well, grid and spawns"; Awash_20261203_v5, installed)
- forge_palette.py places only the Forge grid; the spawns stay (gameplay.py). The test rings (natural pieces, the stock crate,
  the 12-piece building showcase) come back with AWASH_TEST_PLACEMENTS=1 for checks. All pieces remain in the Forge menus.
- Thumbnail: a fresh --nohud capture from the grid (point -14 -14 -44 facing 1.25 rad: grid, islands, sky; .local\awash\thumb\points.txt)
  kept as .local\awash\preview.png. Seen in the map list and in game (`.local\awash\light-tests\v20261203-v5-clean-thumbnail.png`).
  A small blue jagged shape at an island's waterline shows from some angles (not investigated).

## Measurements
- Level shell: ~60,000 polygons (35 islands most of it); package 72 MB of ~157 MB.
- Natural pieces (render triangles; small/medium/large share one mesh, but Halo 3 crates cannot scale, so each size is a
  separate model): rocks 600-6,000; terrain hills/flats ~12,000, cliffs ~18,500; trees 500-10,000.
- Hill: 12,196 render tris, 5,980 collision faces, 3,656 physics faces. Its textures were 2048 (colour), 1024 (normals),
  4096 (macro normal); used at 512.

## Open
Haze and lighting kept as they are (user 2026-12-02); ocean flat dark blue; terrain third layer (two of three blended);
the rest of the scenery set (polycount reduction likely needed for the 360); a real preview
image (the package uses the island texture). Not tested on the Xbox 360.
