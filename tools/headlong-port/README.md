# Headlong (Halo 2) -> original Xbox 360 Halo 3

Straight port of Bungie's Halo 2 multiplayer map Headlong (2004) from the Halo 2 Editing Kit, the same route as
Tombstone, Beaver Creek and Elongation (`tools\map-review\speed-review\H2-PORT-RECIPE.md`). Started 2026-11-28.

- Source: Halo 2 Editing Kit `C:\Programming\GitHub\OpenH3M\.local\h2ek-source`, scenario
  `scenarios\multi\headlong\headlong` (tool extract-structure-data -> Bungie's own `headlong.ass`, ASS version 1).
- Halo 3 kit folder: `levels\test\headlong` in `C:\Programming\GitHub\OpenH3M\.local\h3ek-source`.
- Work folder: `C:\Programming\GitHub\OpenH3M\.local\headlong` (scripts, logs, Halo 2 XML exports, survey runs).
- Build: `C:\Programming\GitHub\OpenH3M\.local\headlong\rebuild.sh <Headlong_YYYYMMDD_vN>` (kit cache -> 360 conversion
  on the Last Resort / zanzibar slot -> payload -> preview -> LIVE package). The candidate is left in
  `C:\Programming\GitHub\OpenH3M\.local\headlong-kit\`; it is staged in the game's DLC folder only after it passes.
- Map ID 1760 "Headlong" (`build_dlc_payload.py` row).

## Steps taken

1. Geometry: `headlong.ass` (97 materials, 16,487 triangles incl. portals/sky). `ass2_edit.py` (work folder) renames
   `+media` (Halo 2's ocean plane, which Halo 3 ignores) to `water_blue_ocean!` (render only) and drops the 20
   teleporter-glow triangles (stock Halo 3 teleporters carry their own effects).
2. Materials: every material name resolved against the Halo 2 BSP's own shader list (70 shaders + 1 concrete shader
   the BSP list omitted). `tombstone_shader_plan.py` gained the templates Headlong uses (each mapped to an option set
   that exists on the original disc; list in `.local\headlong\disc-shader-opts.txt`). 129 textures converted; two
   `_bmp`-named bump maps set to bump usage by hand.
   - Ocean: stock Last Resort water (`zanzibar_water_awesome.shader_water`) under the Halo 2 name.
   - Palm trees: Last Resort's stock palm shaders (`palm_frond_a.shader_foliage`, `palmtree_bark_a.shader`), the same
     Bungie palm asset carried into Halo 3 (texture match 0.989 against Last Resort's frond); their textures are already
     in the zanzibar slot.
3. Props: 56 Halo 2 crates/scenery with the same stock Halo 3 object placed as stock crates at Halo 2's positions and
   rotations, "create at rest" as stock Last Resort (`place_props.py`): 12 crate_multi_single, 11 fusion coils, 11
   crate_tech, 8 crate_tech_giant, 3 crate_packing, 3 crate_multi, 2 AP-turret cases, 1 battery, 1 crate_packing_giant,
   1 pallet, 1 dumpster (Halo 2 city dumpster -> stock Halo 3 industrial dumpster).
   Folded into the level as fixed instanced geometry (no Halo 3 counterpart; `ass2_add_instances.py`, highest LOD only):
   bus, (8 road cones until v8; stock Halo 3 movable cones from v9, see User decisions), 2 vending machines, 2 air tanks, crush barrel, 2 facade signs (their glass dropped), 6 red + 6 blue
   bridge marker lights. About 2,200 triangles in all.
   Omitted: hanging beam and plate on the crane (30-40 units up, out of play), 3 flashing red aviation flares, 8 Halo 2
   flag bases (Halo 3's CTF objects carry their own), the vending machine's invalid-shader part.
4. Gameplay (`h2_gameplay_to_h3.py`, which now maps vehicles): 183 respawn points; 33 weapons, 33 grenade pickups,
   overshield and camo; Warthog, Gauss Warthog, 2 Ghosts, Banshee, 2 machine-gun turrets (Halo 2 AP turret); CTF,
   assault, oddball, 12 territories, 5 King of the Hill hills; the one-way teleporter as stock sender/receiver.
   Not ported: Halo 2's 4 sniper/rocket ammo packs (Halo 3 has none).
5. Scenario: multiplayer, kill volume `kill_shark` (the ocean; Halo 2's only active kill trigger; Halo 3 treats
   `kill_*` trigger volumes as kill volumes). Halo 2's `kill_bldg1-4` were not in its kill-trigger list and are not
   ported. (v1/v2 used stock Last Resort's sky; replaced, see 6.)
6. Sky and lighting (user 2026-11-28: "Lighting levels need to match Halo 2 and its sky"), Tombstone's method:
   - Halo 2's own sky `scenarios\skies\multi\headlong\headlong` (earthcity evening sky: dome, low clouds, mist,
     scattered sunlight; 184 triangles) as `levels\test\headlong\sky\sky.scenery`: tool extract-render-data, geometry
     scaled by the sky tag's render model scale (150) and turned by its global sky rotation (190 degrees)
     (`jms_scale.py`), `tool render levels\test\headlong\sky draft` (final crashes in the kit's PRT pass on the hidden
     desktop; a sky needs no PRT), shaders `headlong_sky_shaders.py`, model/scenery copied from Tombstone's sky.
   - Sky lights `headlong_sky_lights.py` (Halo 2's own sky values, user 2026-11-28 "Can you not translate the original
     values?"): sun at Halo 2's direction turned by the sky rotation (heading 305, pitch 60; the sky model's painted sun
     glow lies 28 degrees from the light in sky space, so light and model turn together) in Halo 2's sun colour
     (0.616, 0.443, 0.282); 199 sky-glow lights in Halo 2's outdoor ambient colour (0.733, 0.573, 0.424). The
     sun/shade balance is Halo 2's own lightmap's (`lightmap_levels.py`, 2.3 million lit texels, two clear peaks:
     sunlit 0.685, shade 0.221 -> sky glow on a floor 0.48 x the sun). Sun strength = stock Last Resort's (Halo 3
     exposure reference; Halo 2's 'power 0.3' has no known Halo 3 equivalent). v3-v5 used a near-white sun measured
     from the lightmap instead; the user found that "very off from Halo 2".
   - Haze `headlong_atmosphere.py`: Halo 2's atmospheric fog (colour 0.396,0.263,0.180, start 40, opaque at 130) as a
     Halo 3 sky atmosphere (`levels\test\headlong\headlong.sky_atm_parameters`, Last Resort's structure, one map-wide
     setting): Halo 2 fog colour, Halo 2 sun position, scattering without Rayleigh blue, distance bias -40. Strength
     tuned against screenshots (Mie 1; intensity 7 in v6 washed the far horizon near white, 3.5 from v7). Halo 3's
     scattering model is not Halo 2's linear fog, so the match is visual.
   - Fixture glow `headlong_fixtures.py`: Halo 2 emissive power x 32 (Elongation's calibration) on the light-fixture
     materials (fluorescents 0.25, streetlamp covers 1.0, billboard lights 0.4 from Halo 2; down-lamps, dome lights
     and bridge markers have no Halo 2 value and use 0.25). v4 also put omni lights at each fixture and used 1 for the
     unset ones: the blue base blew out to white; Halo 2 lit these by emission only, so v5+ do too.
   - 19 baked lights at Halo 2's placed light objects (`headlong_lights.py`; omni, colours by type).
   - Bake `bake.py ... medium --blob 333` (30-45 minutes).

## Package (staged 2026-11-29)
- `Headlong_20261203_v1`, content ID **4CD93F4042C54B41A7158CCB2A5FDA259B7E138B**: v4 plus the ODST "Destiny Awaits"
  poster as an easter egg on the wall above the upper shotgun (see "Destiny Awaits poster"). Staged 2026-12-03,
  replacing v4 (deleted); the staged file is byte-identical to the build photographed in `walk-runs\poster2`.
- Previous: `Headlong_20261130_v4`, content ID 9EB6F2C636ABAAF916FF9F735EC82197D4E5654C: v3 with the HUD third pass (CE Magnum
  keeps its aiming circle while zoomed; DMR icon at the stock Battle Rifle icon's size and place; see "Forge weapons,
  HUD third pass"). Staged 2026-11-30, replacing v3 (deleted). Owner tested in game 2026-11-30: both weapons "perfect" (my scripted Forge run, `weaponsun-forge-ce`, landed on Guardian: timed menu presses while another game instance was loading).
- Previous: `Headlong_20261130_v3`, content ID DD969E32572757E6D4CABF6883ACC78F804767A2: v2 plus the weapon fixes (CE Magnum
  zoom with the Battle Rifle scope, DMR firing with Reach's own sounds, DMR HUD icon; see "Forge weapons, second pass").
  Staged 2026-11-30, replacing v2 (deleted). Installed copy loads (`run-installed-v11`).
- Previous: `Headlong_20261130_v2`, content ID 65FAD81F41EAFB2097E6B02F8663D0EDE7B48965: v9 plus the ramp as lightmapped level
  geometry (rebaked) and a new menu thumbnail. Staged 2026-11-30, replacing v9 (deleted); map file 82 MB. Installed copy
  loads, 30 FPS at the ramp (`run-installed-v10`).
- Previous: `Headlong_20261129_v9`, content ID C694E167F4C22AB05ADC931A94351358A841E6DD: v8 plus the CE Magnum and Reach DMR
  as Forge-only weapons and a Forge budget of 1,084 (see "Forge-only CE Magnum and DMR" below). Staged 2026-11-29,
  replacing v8 (deleted); map file 81 MB. Installed copy loads (`run-installed-v9b`).
- Previous: `Headlong_20261129_v8`, content ID E746DFE3922FF085CFBDBE2C1B0568FE1DFF6C09: v5 plus the second-playtest fixes
  (ramp mesh subdivided and rebaked, teleporters at floor height, lift sound, wall-lamp emissive 4.5; see "Second
  playtest" below). Staged 2026-11-29 in the game folder, replacing v5 (deleted); map file 77.8 MB, 360 of 640
  placements. Installed copy loads, 30 FPS at the checked spots (`run-installed-v8`). Blast-mark squares and the
  staircase visibility fault are NOT fixed in v8.
- Previous: `Headlong_20261129_v5`, content ID 03A25548FE830D5EAE62112EC0C2B1C039C32382: v2 plus the playtest fixes (see
  "Playtest fixes" below; ramp rebake, hanging loads cast no shadow). Staged in the game folder, replacing v2
  (content ID FA03346F19A726E9B8D25E2FF8DD7BDF87A4A8C3, deleted); map file about 77 MB. Loads, 30 FPS at the checked spots.
- `Headlong_20261129_v2`, content ID FA03346F19A726E9B8D25E2FF8DD7BDF87A4A8C3: v9 plus the ODST materials (see
  "Halo 3: ODST New Mombasa materials" below); replaced v9 (deleted); map file 76.5 MB.
- Previous: `Headlong_20261128_v9`, content ID **6C4E9F571F10580D3FBA4DE894FDE4931CAA2479**, map ID 1760 "Headlong", built on the
  Last Resort (zanzibar) slot: v7 plus Halo 2's steam lifts and stock Halo 3 movable cones. Staged as the only copy in
  `C:\X360\OpenH3M\content\0000000000000000\4D5307E6\00000002\Headlong_20261128_v9`, replacing v7 (content ID
  8064D1582CF4E008619B64B841DE376DFCCA6667, deleted); v1-v6 and v8 were candidates in `.local\headlong-kit`, deleted. Preview: Halo 2's own Headlong menu picture (`ui\global_bitmaps\map_shots\map_mp_headlong`).
- Console budget (serialized limits): map file 75 MB of the 150 MB cached-file limit; 356 of 640 object placements (v9);
  Forge palette 90 entries (Sandbox stock palette) of 256.
- Water mapping: `water_materials.py` gained the identity mapping of stock Last Resort's ocean template.

## PC-port checks (hidden desktop, `.local\headlong\survey.sh`)
- 21 points (team bases, middle, vehicles, sniper, sword, rockets, beam rifle, overshield, camo, teleporter ends, lift
  bases, 6 random respawn points): the map loads every time, the player stands at every point (no fall-through), weapons
  and vehicles are at Halo 2's positions (pickup prompts seen), 30 FPS (the cap) everywhere on v6/v7.
- Installed copy tested in place (`run_pc_port.py --installed C:/X360/OpenH3M --skip-install`): v7 loaded (27 FPS in
  the first seconds at the first point, 30 at the others); v9 loads, 30 FPS at 5 of 6 points, 28.5 at one, cones on the
  street (`run-installed-v9-*`). Lift effect (The Pit's airlift) is in the converted map but was not seen in a
  screenshot (the frames during a ride face the dim shaft wall). Shots: `.local\headlong\run-installed`, `run-v6-*`, `run-v7-h1`.
- Not tested: Xbox 360 hardware, split-screen, more than one player, driving vehicles, the teleporter, game modes other
  than Slayer.

## User decisions
- Headlong steam lifts override, user 2026-11-28 ("Port H2's lift"; relayed by the Maps session): port Halo 2's own
  lift object (`scenarios\objects\multi\headlong\steam_lift`), its forces and placement, for Headlong's two steam-vent
  lifts, with The Pit's stock Halo 3 lift effect (`levels\multi\cyberdyne\fx\airlift\airlift`), as Tombstone. This
  stock-asset override covers those two lifts only. (Not added to AGENTS.md; that is left to the user.)
- Road cones, user 2026-11-28: "Road cones must not be fixed scenery. The others are fine." The 8 cones are stock
  Halo 3 street cones (`objects\gear\human\industrial\street_cone\street_cone.crate`, movable) at Halo 2's positions
  (`place_cones.py`); the bus, vending machines, air tanks, barrel, signs and bridge lights stay fixed level geometry.

## Steam lifts (v8+)
- `levels\test\headlong\objects\steam_lift`: render and physics sources from Halo 2's extract-render-data /
  extract-physics-data (render = one placeholder triangle with Halo 3's stock invisible shader, plus the
  direction_up / direction_out markers; physics = the power_up and power_out pills), `tool render ... draft`,
  `tool physics`; model and crate copied from Tombstone's ported lift (attachment: The Pit's airlift effect; Halo 2's
  hvac_steam effect and its two lift sounds not ported, as Tombstone). `headlong_lift.py` writes Halo 2's values: pill
  ends exactly as Halo 2 (the kit import shifts them by one radius), phantom types (up: axis 2 / 6, direction 8 / 4.5;
  out: axis 5 / 7, direction 12 / 5), materials -> phantom types, fixed rigid body. Placed at Halo 2's two positions
  and rotations (`place_lifts.py`).
- Test (v8, movement trace, player placed on the vent, no input): vent 1 (-12.03, 27.75) carried the player up about
  5 units and out 3.3 units to the upper floor (-15.4, 27.7, 9.0); vent 2 (-28.29, 6.49) from 3.3 to 9.5 in about 2.5 s,
  then 3.3 units out, landing on the upper floor at (-28.29, 9.77, 7.95). (In a run where vent 2 was the second
  benchmark point the player was not moved; tested alone it worked at once.)

## Rebuild order note
A structure import resets the lighting info: after any `tool structure`, rerun `headlong_lights.py` then
`headlong_fixtures.py` before baking.

## Open items
- Lighting match is by Halo 2's sky values plus visual tuning (haze strength); a side-by-side with Halo 2 has not been
  made (Halo 2 cannot be run unattended here).
- Fresh map thumbnail (user 2026-11-29): once the visual upgrades are finished, replace the menu preview (currently
  Halo 2's own Headlong picture, `.local\headlong\preview.png`) with a new shot of the upgraded map, no weapon in view.

## Halo 3 New Mombasa material trial (2026-11-28, user: "Halo 3 New Mombasa swap"; not staged yet)
- `.local\headlong\voi_swap.py`: 7 tiling Headlong materials replaced by stock Halo 3 materials from The Storm
  (`levels\solo\040_voi`): grey metal cladding, white building faces, finished concrete, concrete walls and smooth
  concrete floor -> `concrete_a_pattern_grey`; concrete floor tiles -> `concrete_c`; dark metal -> `metal_b_trim`.
  Materials painted to fit their geometry keep Halo 2's art (uv_density.py: those repeat over 20-100 units).
  Comparison sheets of candidates: `.local\headlong\voi\sheet_h2.png`, `sheet_h3.png`.
- Rejected: light metal (the largest surface) -> `metal_i_generic_cruddy` rendered pink-purple under Headlong's orange
  sun (v10-v13); light metal stays Halo 2's. (Swapping the tint and detail textures and turning off shine did not
  change it; the cause was the material choice.)
- Candidate `Headlong_20261128_v14` (`.local\headlong-kit`): map file +1.5 MB (the Voi textures are 256-512 pixels;
  the Halo 3 look comes from their detail/relief layers), 30 FPS at the six checked spots. Before/after:
  `.local\headlong\materials-before-after.png`. Halo 2 versions of the swapped shaders: `.local\headlong\superseded\h2-shaders`.

## Halo 3: ODST New Mombasa materials (2026-11-29; staged as Headlong_20261129_v2)
- User decisions, 2026-11-29: "Go further" on the material trial; "Pay attention to shader types as well. Don't just
  replace diffuse"; "Halo 3 ODST is allowed. The version of Halo 3 multiplayer (Mythic) we use is the disc 2 of ODST, so
  the player will have it."; "ODST textures should replace, not add to, the size. Scale them for 360 as we'll be using
  the MCC release for easy reference." (Override of the stock-H3-first asset rule for Headlong's materials.)
- Source: H3ODSTEK (D:, read only); `levels\atlas` shaders/bitmaps and `shaders\` unpacked to `.local\h3odstek-source`;
  read with `.local\odst-swap\OdstSwap.exe` (MaterialSwap built on the ODST kit's ManagedBlam, used read-only).
- `.local\headlong\odst_port.py` (plan written to `.local\headlong\odst-shader-plan.json`):
  - Repeating materials take the ODST material whole, its textures and its shader type: light metal -> `hub_simple_panel`
    (dark tint), grey metal cladding -> `hub_simple_panel_light`, white building faces -> `concrete_finished_plain`,
    finished concrete and smooth floor -> sc130 `concrete_finished`, concrete walls -> `wall_concrete_finished`,
    concrete floor tiles -> h100 `bsp_concrete_panel` (scaled to Headlong's 3-unit repeat).
  - Materials painted to fit their geometry (sloped faces, building lines, stained concrete, painted wall, building
    straight, metal panels/trim/copper/blue panels/weathered steel, the three streets) keep Halo 2's base and bump art
    and take an ODST material's shader type, detail and relief-detail layers and shine (concrete -> concrete_finished_plain,
    metal -> hub_simple_panel_light, street -> ODST street); detail scales set from each material's world size.
  - Every option set used is on the original disc; night-only parts left out (self-illum street lights; ODST's night
    reflection cube replaced by stock Halo 3 `human_optics`). Dark metal keeps The Storm's `metal_b_trim` (v14).
- Textures: 15 ODST textures exported, shrunk to 512 (detail maps 256), imported with the H3EK (normals as ZBrush bump,
  DXN; colour DXT5). MCC stores many ODST colour textures with a linear curve: re-encoded to xRGB before import or they
  come out far too dark. ODST texture total in the map: 3.6 MB. One bump ODST took from Halo 3 (bunkerworld
  `concrete_detail_bump`) is used as stock.
- Size: the converter brings each new shader type from a disc map with that map's sample textures; for Headlong it now
  retires the unused ones (`--prune-donor-bitmaps`, new converter switch, same routine Forge Gulch/Island use): -8 MB.
  Map file 76.5 MB (v9 staged 75 MB, v14 76.5 MB).
- `Headlong_20261129_v2` (staged; content ID FA03346F19A726E9B8D25E2FF8DD7BDF87A4A8C3): loads, 30 FPS
  at the six comparison spots (`run-o2-s1`, `run-o2-p1`). Comparison v9 / v14 / v2: `.local\headlong\materials-odst-compare.png`.
  Halo 2 shader versions for a revert: `.local\headlong\superseded\h2-shaders`.

## Playtest fixes (user 2026-11-29, v2 playtest)
User: "Teleporters are busted. Replace with Halo 3's. Cranes may need material fixes on their arms. There should also be
a beam hanging from one of the cranes [two hanging objects, one from each crane]. There is z-fighting on the ramped road.
Rockets leave square decals. Be sure that all ordnance decals and such are Halo 3's. Flare of indoor lights is a bit
high." Also: the pale panelled wall too bright.
- Surface types (`.local\headlong\surface_types.py`, `surface-types.json`): 69 of 77 Headlong materials had no Halo 3
  global material ('material name'), so impacts used default_material and drew plain squares (Prisoner finding). Each
  now carries its Halo 2 material's surface type (all exist in Halo 3's globals), so Halo 3's own impact effects,
  decals and footstep sounds are used.
- Teleporters: they already were stock Halo 3 sender/receiver crates, but owned by the defender team (from Halo 2's
  flag team); stock Halo 3 maps make teleporters neutral. Set neutral; `h2_gameplay_to_h3.py` now always places
  teleporters neutral.
- Crane arms: `crane_girder` (alpha-tested) had no alpha_test_map, so the holes drew as speckle; now Halo 2's diffuse
  alpha (as girders_a).
- Hanging loads (`.local\headlong\hanging_objects.py`): Halo 2's hanging_beam and hanging_plate crates (cable on a ragdoll
  constraint to the world, load on a limited hinge), extracted with the Halo 2 kit, rebuilt with the H3EK (render
  draft, collision, physics), Halo 2 damping, placed at Halo 2's positions. Plate materials street_highway(_border,
  _bottom) built from Halo 2's shaders. Stock-asset policy: no Halo 3 equivalent exists; user asked for them.
- Indoor light flare: self-illumination of fluorescents, cyclotron lamps and dome lights halved (constant 0.5).
- Pale wall: `hl_concrete_wall` (ODST wall_concrete_finished) albedo lowered, specular 0.65 -> 0.35, area specular
  0.6 -> 0.25 (`odst_port.py` TUNE).
- Ramp: in Bungie's level source the upper ramp piece (%highway_segment02) starts 0.2 units past and 7 cm above the
  lower piece's road end; `ramp_join.py` moves it to meet exactly (`headlong.v5.ass`), level re-imported, lights and
  fixture glow reapplied, rebaked (medium, blob 333). (Level-source pieces carry a pivot transform; `coplanar.py`
  now applies it.)
- Converter: `--prune-donor-bitmaps` (see above) stays on.

## Second playtest (user 2026-11-29, v5): findings and fixes
User: "Z-fighting on ramps is still a thing. A teleporter is floating above the surface. Weapon decals still show cards.
Light glare still present. Staircase in the building by the brute shot cuts out vis", "Man cannon also has no sound", and
"Stop guessing and work from code". Work folder scripts: `.local\headlong\study\` (geometry loader `geom.py`, compiled-BSP
readers `clusters.py`, `sbsp_errors.py`, converted-map probe `probe_out.py`, shader disassembler `disasm.py`).
- Ramp. Not z-fighting: the level source has no overlapping faces at the ramp (`joint2.py`), and a still camera shows a
  fixed pattern that changes only with the view (`walk-runs\ramp1`, `ramp2`). The two ramp pieces are instanced geometry;
  the H3 tool lights all 201 Headlong instances per vertex (compiled BSP: `lightmapping policy` per-vertex on every
  instance; stock per-pixel instances carry a lightmap texture layout that Halo 2's instance meshes do not have, and
  setting the policy by tag edit makes the bake assert in faux_rasterizer.cpp). The ramp mesh was 80 triangles with
  panels up to 10 square units, so the per-vertex lighting and its highlight spread over each panel as wedges and bands.
  Fix: `ramp_subdivide.py` cuts that one mesh (level-source object 30) until no edge is longer than 0.6 units
  (80 -> 3,364 triangles per piece, same outline and area, every edge still shared by two triangles) ->
  `headlong.v6.ass`, re-imported (`import-9.log`, same notes as import-8), lights and fixtures reapplied, rebaked.
- Teleporters: the sender sat 16.5 cm above its floor and the receiver 6 cm (Halo 2 flag heights; floors measured from
  the level source). Both now at floor height: receiver (-8.188854,-4.55614,10.35), sender (6.441324,-4.525411,7.5).
- Lift sound: `lift_sound.py` places The Pit's own air-lift sound (stock sound scenery
  `sound\device_machines\doors_lifts\cyberdine_fan_wind`, The Pit's placement settings) at both steam lifts.
- Light glare: the lamps in the user's shots are the wall down-lamps (cyclotron_lamp) and dome lights; their baked
  emissive power (Halo 2's 0.25 x 32 = 8) lit the wall around each lamp to white, which bloomed. Now 2.5
  (`headlong_fixtures.py`); ceiling fluorescents, streetlamps and billboard lights unchanged.
- "Decal cards". Reproduced with the brute shot on the floor beside its spawn (`walk-runs\decal3`, `decal6`): a
  rotated square, static for 10 s. Control: the same shot on stock Last Resort concrete leaves a clean star
  (`walk-runs\stock1`), so it is Headlong-specific. Established from data: Headlong's collision surface types reach the
  converted map intact (`coll_mats.py`, `probe_out.py`), and its explosion decal systems and textures are the stock ones.
  The stock decals (`fx\decals\impact_explosion\explosion_*_hard_metal*`: `explosion` double-multiply and
  `blast_scorch_medium` multiply, both with specular = modulate) leave colour unchanged at the card border (texture
  0.502 / 1.0 there; compiled shaders `_0_4_0_1_0_0`, `_3_2_0_1_0_0`: rgb = neutral + fade * (tex - neutral)), but
  write alpha = texture alpha * fade, and the texture alpha is 0 over the whole border: the surface's specular mask
  (albedo alpha) is rewritten over the full square. A/B builds on the hit floor material (headlong_grating_darkgrey):
  environment map off -> the square turns darker than its surroundings instead of lighter; surface type changed to
  thick metal -> no change. Open: whether dropping "specular mask from diffuse alpha" on the affected Headlong
  materials removes the square (A/B prepared on that one material, needs a game run).
- Staircase visibility: not reproduced (`walk-runs\stair1`, `stair2`, `run-stairs1`). Data checked: the compiled BSP
  records no open edges or errors at that stairwell (its 16 open edges and 86 ambiguous connections are all on small
  instances elsewhere), no seamsealer faces there, and the stairwell cluster (6) connects to the room above (12) through
  a 5.4 x 4.5 horizontal portal at floor height z = 10.4 and to the mid level (1) through one doorway portal.
- "Decal cards", traced from code and data (replaces the open question above; no game runs):
  1. The converted map's decal systems, decal shader templates and decal bitmap resource locations are identical to
     stock zanzibar.map (`study\decal_trace.py`: 190 tags byte-identical, 59 differ only in relocated pointers;
     `study\resource_trace.py`: 68 decal bitmaps, same shared file, block, sizes, hash and offsets).
  2. Inside its quad an explosion decal changes one thing only. Compiled decal shaders (`study\disasm.py`):
     rgb = neutral + fade * (texture - neutral), and the textures are neutral at the quad border (0.50 / 1.00,
     `study\explosion_decals.py`), so colour is untouched there; bump option = leave on the metal variants, so normals are
     untouched; alpha = texture alpha * fade is written with specular = modulate, and the texture alpha is 0 on the
     whole border in all 15 variants. The decal therefore rewrites the albedo buffer's alpha (the specular mask) over
     the full quad.
  3. A material reads that channel only with specular mask = from diffuse: the lighting shaders of a `_x_x_x_1_...`
     template load the albedo buffer as .xyzw, those of the `_x_x_x_0_...` sibling as .xyz (`study\disasm_all.py` on
     `_0_1_0_1_1_1...` and `_0_1_0_0_1_1...`).
  4. Headlong's metal-typed materials are dark with strong specular (dark_metal, a Halo 3 040_voi material: specular
     coefficient 4.0 under a mask averaging 0.12), so the rewritten square is plain; stock Last Resort concrete (same
     template class) shows a clean scorch because its specular is a small part of its look (`walk-runs\stock1`).
  The two A/B builds changed nothing because the converter had no exact disc template for the A/B option sets and fell
  back to `_0_1_0_1_7_2` (mask from diffuse) for that material (build report: `approximation: true`).
  Fix prepared: `no_spec_mask.py` moves the 21 metal-typed mask-reading materials to no-mask templates that exist on
  the disc (exact sibling for the ODST metal panels; where no sibling exists the second albedo detail layer, the
  per-pixel environment map or the detail bump is dropped) and multiplies each specular coefficient by the mean of
  the mask it used. Concrete-typed and glass materials unchanged.
- Light glare, second pass: emissive power 2.5 removed the glare but left the lamp-lit rooms far too dark (corridor
  floor 237 -> 67 of 255, `run-v6-a`); set to 4.5 and rebaked.
- v6 candidate checks (hidden desktop): ramp bands gone in six views (`walk-runs\v6ramp`); walking onto the sender
  teleports to the receiver (`walk-runs\v6tele`); 30 FPS. v6 not staged (rooms too dark; superseded).
- Result of the no-mask fix (candidate v7, `walk-runs\v7brute`): the square is unchanged, lighter than its
  surroundings (linear-light ratio about 1.2 on the grating floor, 1.8 on the dark_metal wall), on materials that no
  longer read the specular mask. So the square does not come through the specular mask alone; step 2 or 3 of the
  trace above is incomplete (the MCC PC shaders were read, not the console's). `no_spec_mask_revert.py` restored the
  21 materials (options and coefficients from the pre-edit dumps); v8 carries the original materials. Open. Not yet
  done: the same shot on a stock map's metal-typed surface (splits a Headlong fault from PC-port behaviour), and
  reading the console (Xenon) decal and lighting shaders.
- Lamp level accepted by the user ("Lights are fine now", 4.5). Ramp check rule (user): more than one picture, from
  slight angle changes; v8: nine views across turns and steps, clean (`walk-runs\v8ramp`).

## Forge-only CE Magnum and DMR (user 2026-11-29: "I want them here"; "only need to be Forge items")
The two asset-library weapons (`work\asset-library\ce_magnum`, `reach_dmr`; user override of the stock-asset policy for
these assets, recorded there) are in Headlong's Forge weapon list and nowhere on the map.
- Route. Inject360 cannot open the converted Headlong map (Blamite: string segment not aligned), so the weapons go in
  before conversion: `Inject360 port` from `.local\asset-kit-h3\maps\asset_library_test.map` into a private copy of
  the stock slot map (`.local\headlong\weapons\zanzibar.map`; 25 tags injected, 44 stock tags reused: animations,
  firing effects and sounds, HUD), with the pickup strings of `port_asset_library.ps1` and no retargets; then
  `.local\headlong\weapons
esalt.py` gives the 25 injected tags stock-style datum salts (Blamite salts them 0x4153;
  the engine's simulation definition table is searched with signed differences and the converter checks it).
- Converter (`build_scenario_checkpoint.py`): `--forge-extra-weapon TAG=LIKE|KEY|LABEL` appends one Forge weapon row per
  weapon, cloned from a stock row (CE Magnum from the Magnum's, DMR from the Battle Rifle's: limit, price $2), with a
  new label; a basis that differs from the disc map is accepted only with this option and only inside the project.
  `--forge-budget-extra N` adds to the slot map's native Forge budget. Both are set in `.local\headlong
ebuild.sh`
  (`WEAPONS=0` builds without them).
- Forge budget (user 2026-11-29: "You can increase the budget by a good $200"): the native budget is 700 and Headlong's
  default objects cost 884, so Forge showed $0 and every item type not already on the map was greyed out (stock
  Assault Rifle included). Budget is now 1,084 = 884 + 200 usable.
- Checked on the hidden desktop in Forge (`.local\headlong\weapons\forge_test.sh`, runs `run-forge-ce`,
  `run-forge-dmr`): both rows are listed ("CE MAGNUM", "DMR", $2) and selectable, each spawns its own model (pistol;
  scoped rifle with lit ammo counter), budget reads $198 after one placement. Normal mode: map as v8.
- NOT checked: picking up, firing, sounds, damage in play. The scripted pick-up fails for the stock Magnum too (the
  script, not the weapons), so these need a person. Tag values (damage 25 / 17.5 and the rest) are in the asset READMEs.

## Ramp as level geometry and new thumbnail (2026-11-30)
- Ramp (user: "Still issues with this road, though far less noticeable now"): the two ramp pieces were instanced
  geometry, which the H3 tool lights per vertex; subdividing (v8) reduced the patches but could not remove them.
  `headlong.v7.ass` renames the two instances (`%highway_segment` -> `highway_segment_lower`, `%highway_segment02` ->
  `highway_segment_upper`; the `%` prefix is what makes them instances), so they import as ordinary level geometry and
  get lightmap pixels like the rest of the level (from `headlong.v5.ass`, the original ramp mesh; the subdivision is not
  needed). Import `import-10.log`: same notes as before plus 8 "overlapping surfaces" reports, all on the ramp's side
  walls (inner and outer kerb faces, back to back by design, not visible faces fighting). Lights and fixtures reapplied
  (wall lamps 4.5), rebaked medium (blob 333, 44 min). Check: nine views across small turns and steps
  (`walk-runs\v10ramp`, user rule: more than one picture from slight angle changes): even lighting, no patches.
- Thumbnail (user: "Just make a --nohud switch that turns off the hud and guns for screenshots, then grab fresh
  thumbnails"; "one between the second and third positions ... get the ramp road as part of the thumbnail shot"): full
  frame from (7, -11, 6.1) facing 1.872 rad, taken with the PC port's new `--nohud` switch (`run-thumb6\spawn-2.png`,
  copied to `.local\headlong\preview.png`): yellow-windowed tower, the ramp, the New Mombasa billboard.
  Halo 2's original preview is kept as `.local\headlong\preview-h2.png`.

## PC port: --nohud (screenshots without HUD and first-person weapon)
`halo3mp\src\map_benchmark.cpp` (developer build; used with the spawn benchmark, `run_pc_port.py
--extra-args=--nohud=true`). Worked out from the game's own code (no guessing of offsets):
- Script command table: the Mythic executable's function table matches Assembly's Halo 3 script list one-to-one by
  signature (all 1,473 commands; `.local\headlong\study\hs_align.py`), which gives each command's code address.
- HUD: `chud_show` (0x822EEBC0) sets byte 324 of the block at TLS+348; every HUD element asks 0x8213F490 "shown?" =
  flag[0] && flag[element]. The flag itself is restored every frame, so the switch makes 0x8213F490 answer "no".
- First-person weapon: `camera_set_flying_cam_at_point` (0x822F2488) shows the route: director (TLS+268, 352 bytes per
  user) -> director_set_camera_mode (0x82211DD8) mode 2 (flying) -> camera vtable +20 position, +24 forward. At each
  capture the switch puts the flying camera at the player's exact eye position and direction (re-applied every frame,
  because multiplayer camera code switches back to first person each frame), moves the player two units behind the
  camera, captures, then restores the first-person camera.
- Built into `C:\X360\ISOs\H3M\.local\OpenH3M-source\work
exglue-sdk\out\win-amd64\halo3mp.exe` (the test build);
  the installed `C:\X360\OpenH3M\Spartan.exe` does not have it yet. Default off; no effect without the switch.

## Blast-mark squares: PC-port fault (2026-11-30, finding from the Reflection session)
Not a Headlong or map-data fault. The PC port blends Halo 3's albedo buffer in gamma space
(`gamma_render_target_as_unorm16` forced off in `halo3mp\src\halo3mp_app.h`), so double-multiply decals brighten their
whole square; it reproduces on stock Valhalla. Decal data in converted maps is identical to stock (also found here,
"Decal cards" above). No map-side fix; the port fix awaits the user's go-ahead. Details:
`tools\reflection-rebuild\README.md`, section "Blast-mark / bullet-mark squares". The earlier map-side attempts (surface
types, no-mask materials) are superseded; the no-mask change was reverted.

## Forge weapons, second pass (user 2026-11-30)
User: "CE Magnum ... has no zoom texture"; "use the standard Magnum's zoom" (the stock Magnum has none; user chose the
Battle Rifle scope); "Use the Halo 3 HUD icon" (CE Magnum); "DMR uses Battle Rifle sound and should use the canonical
sound"; "The DMR icon is the bigger win". The CE Magnum equip look was confirmed fixed by the user's own test.
- Recipe: `.local\headlong\weapons\port_weapons.sh` builds the basis `.local\headlong\weapons\zanzibar.map`:
  1. Inject360 port of both weapons from the asset-library MCC test map (rebuilt 2026-11-30 with the new HUD tags);
  2. Inject360 port of Forge World's DMR firing effect (`dw3\r3ach\objects\weapons\rifle\dmr\firing`), with its two
     Reach sounds (marksman_rifle_fire, marksman_lod_far) copied unchanged from the user's Reach 360 forge_halo.map;
  3. `resalt.py`; 4. `set_dmr_fire.py` points only the DMR's firing effect at that effect;
  5. `ce_hud_fix.py`, 6. `dmr_hud_fix.py`: the HUDs rebuilt from the 360's own HUD data. Ported MCC HUD tags carry MCC's
     screen-scale values (widget scales halved, anchors changed; seen as shrunken icons and no ammo number), so
     ui\chud\ce_magnum = stock 360 Magnum HUD's six collections + stock 360 Battle Rifle scope collection, and
     ui\chud\reach_dmr = every value of stock 360 ui\chud\battle_rifle with its two weapon-picture widgets kept on the
     DMR icon.
- Asset kit: `ui\chud\ce_magnum.chud_definition` (Magnum HUD + BR scope collection, TagEdit `paste` op added) and
  `tools\asset-library\reach_dmr\hud.py` (DMR icon bitmap `objects\weapons\rifle\reach_dmr\bitmaps\reach_dmr_hud`, one
  sprite placed like the Battle Rifle's in weapon_scematics; `ui\chud\reach_dmr.chud_definition`). DMR icon drawn from
  the DMR side render in the Halo 3 schematic style: `.local\headlong\weapons\icon\make_dmr_icon.py` (Reach shows weapon
  icons with a font, so there is no Reach image to reuse).
- Checks (hidden desktop, throwaway builds spawning the player with the weapon): CE Magnum zoom shows the BR scope, gun
  hidden while zoomed, HUD with ammo number restored (`walk-runs\zoom1`); DMR HUD shows the DMR icon, zoom works
  (`walk-runs\dmr2`); Forge lists both and spawns the DMR, budget $198 left (`weapons\run-forge-dmr`). Sound not
  checked by me (test runs are muted); the copied Reach sounds are byte-for-byte the 360 originals.
- PC port: scripted input now has stick clicks (LTHUMB / RTHUMB; rexglue-sdk `src\kernel\xam\xam_input.cpp`), used for
  the zoom tests. In the test build only.

## Forge weapons, HUD third pass (2026-11-30)
User: keep the CE Magnum's aiming circle while zoomed ("2X" label not wanted); "DMR placement needs modification. It
needs to match the stock sizes and locations."
- DMR icon: the 360 weapon_scematics sheet is 512 x 256 (half the PC kit's), the Battle Rifle sprite 116 x 37 px. The DMR
  icon is now drawn at that size with the BR content's placement and line weights (`make_dmr_icon.py`, 128 x 64 sheet,
  sprite registration at its centre as the BR's). Checked in game next to the stock BR HUD (`walk-runs\both1`).
- CE crosshair while zoomed: the Magnum crosshair collection (2) had a collection-level "unzoomed" state; it now has no
  collection state, like the stock BR crosshair collection (`hud_assemble.py`).
- Scope ring lost when both showed: every chud widget carries a Runtime Widget Index (0x38), which the official tool
  numbers 0, 1, 2 ... through the HUD (bitmaps then texts, collection by collection; all stock HUDs read so). The copied
  BR scope collection kept the BR's 4-7, the same as the Magnum crosshair's 4-5; with both shown they shared runtime state
  and the scope's ring and edge shading were not drawn (`walk-runs\ce9`, `ce10`). `hud_assemble.py` renumbers each
  assembled HUD as the tool would (ce_magnum 21 widgets, scope now 17-20); zoomed view then shows the BR scope with the
  CE aiming circle (`walk-runs\ce11`).
- Builds that overlap corrupt each other (both rebuild the weapons basis and run the H3 tool in the same folders): run
  `port_weapons.sh` + `rebuild.sh` once at a time. `forge_test.sh` no longer waits for other game instances.

## Destiny Awaits poster (2026-12-01 to 12-03)
User: ODST's "DESTINY AWAITS" poster (Bungie's Destiny tease on Coastal Highway); "put it on a wall in the initial
spawn room where you can find the shotgun. Pick a wall and frame it ... we don't need to forge it"; then circled the
spot on a screenshot; "It's fine where it is".
- Source: the user's own Xbox 360 ODST disc 1 (`C:\X360\ISOs\ODST`, read only), `maps\l300.map` decal
  `levels\atlas\shared\decals\interior\poster_asklon` (256 x 512 DXT5) and its normal map `poster_asklon_bump` (CTX1,
  an Xbox-only two-channel format; decoder in `tools\asset-library\destiny_poster\extract.py`). The Halo: MCC release
  (and so the H3ODSTEK) replaced it with a "FOR HER" / Misriah poster under the same name; compare
  `.local\headlong\poster\l300\compare.png`. Found with read-only contact sheets of l300's textures
  (`.local\headlong\poster\l300_sheets.py`).
- Object `objects\scenery\destiny_poster\destiny_poster.scenery` (official tools; `tools\asset-library\destiny_poster`:
  extract.py, make_jms.py, build.py): flat panel at the decal's size (radius 0.3, aspect 0.5: 0.6 x 0.3 wu), 3 cm thick,
  with a 6 cm frame of stock Halo 3 dark metal (`box_metal_corners` shader copy) standing 3 cm proud; poster material a
  copy of stock `box_labels.shader` (base + bump); model, scenery and collision copied from Standoff's stock door sign;
  lightmapping policy Dynamic (lit by the air probes; no rebake). Render import needs `draft` (final mode computes PRT
  and asserts without a graphics device on the hidden desktop).
- Placement `.local\headlong\place_poster.py`: scenery placement on the wall face y = +0.05 above the upper
  shotgun (14.0, -3.08), centre (14.34, 0.048, 8.15), yaw -90 (facing -Y). Walls found by casting rays through
  Bungie's headlong.ass (`.local\headlong\poster\walls.py`). The kit builds the object into headlong.map directly
  (no Inject360 step).
- Forge attempt (dropped by the user's call): as a crate (Sandbox sand_block_flat copy, fixed physics) it appeared in
  the Forge scenery list but tipped over about 2.5 s after release. The converter keeps the generic
  `--forge-extra-scenery TAG=LIKE|KEY|LABEL` option (forge_world.py), unused by Headlong now.
- Screenshot helper `.local\headlong\look.sh` (up to 3 points, `--nohud`, `PKGPATH` for a candidate package). The
  benchmark camera sometimes drops to the floor below the target and sometimes hovers; read the `[nohud] flying
  camera` line in the run log for the real viewpoint.
- Not checked: the console.
