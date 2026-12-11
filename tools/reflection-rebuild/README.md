# Reflection rebuild from the Reach Editing Kit (2026-11-27)

User direction 2026-11-27: Reflection's stair/ramp/pond/ledge collision must come from Bungie's own authoring, built by the
official Halo 3 tool ("No bespoke stuff. Figure out from HREK"); loaded from the kit files on this PC (no download).
Replaces the ho2h3 (Halo Online cache) route for this map, including its generated stair ramps (tools\ho2h3\Ramps.cs).

Source: Halo: Reach `levels\multi\52_ivory_tower` (Bungie), tags extracted from the official HREK.7z into
`C:\Programming\GitHub\OpenH3M\.local\asset-kit-hrek`. Findings: `tools\ho2h3\COLLISION-360.md` (HREK section).

## Steps (all outputs in `C:\Programming\GitHub\OpenH3M\.local\reflection-rebuild`)

1. `python launch.py import_reach.py` - unchanged Foundry 1.9.19 (portable Blender 5.2.3, both in the earlier workspace
   `C:\X360\ISOs\H3M\.local\OpenH3M-source\work\halo4-to-h3\upstream`) imports the scenario: 3 BSPs, 2904 objects,
   926716 polygons, 13 water surfaces, 35 portals. Source tags unchanged. -> `reflection-reach-source.blend`.
   Bungie's collision authoring arrives as Foundry face modes: `030_cover_walking_surface` (354 faces) and
   `rail_sphere_collision_only` (395) sphere-collision-only, 39 pieces with proxy collision, render-only faces, water.
2. `python launch.py prepare_h3_scene.py 1600 -- 030 --instance-materials m52_bamboo_trim_zen` - Battle Canyon's
   translation (tools\stock-h3-audit\prepare_h3_authoring_scene.py): Foundry transform back to game units, instance policy
   prefixes, proxy collision as '@' collision children, face modes as H3 material flags; unchanged General-101 exporter
   (81e86bf) writes `reflection_030.ass`.
   - Halo 3 limits a cluster's structure section to 32767 vertices (Reach does not): the first import failed with
     cluster 16 at 43198. The bamboo trim (26000 vertices of the structure) is the decorative detail: its visible faces
     become 56 render-only instances (24-unit area groups), and the structure keeps the same faces as collision-only, so
     the collision is Reach's. Trim faces that were render-only in Reach get no collision. (As collidable instances the
     open trim pieces raised one error category each and the tool asserted "too many error report categories".)
3. Copy the ASS to `.local\h3ek-source\data\levels\test\reflection\structure\` and run `tool structure` there.
   Per-vertex (PRT) instances need a Direct3D device, which the private desktop lacks (assert compute_prt.cpp #64
   g_device_9): run tool windowless on the normal desktop (CREATE_NO_WINDOW), as bake.py does.
4. `python reach_gameplay_to_h3.py <scenario.xml> levels\test\reflection\reflection.scenario <sky>` - multiplayer type,
   sky, Reach's 74 initial spawns -> starting locations, 147 respawn points -> stock H3 respawn points (TagEdit; its
   write guard now includes `levels\test\reflection\`). Weapons and game modes: not yet.
5. Draft bake (`tools\map-review\speed-review\bake.py ... reflection_030 draft`), then cache build and 360 conversion as
   for Elongation (`.local\elongation\rebuild.sh`).

## First walking tests (2026-11-27, Reflection_20261127_v3: placeholder grey shaders, draft light, BSP 030 only)

PC port, `run_pc_port.py` with `--benchmark-points` (yaw is in RADIANS) and `--halo3mp_benchmark_track_box`; runs in
`C:\Programming\GitHub\OpenH3M\.local\reflection-rebuild\runs`. Both staircases climbed in one smooth walk, screenshots inspected:
- east flight (steps 243.08 -> 244.12, Bungie's cover over it): start (-18.6,-170.1) facing +x, body 243.43 -> 244.48,
  stopped at the landing wall;
- south-east flight (steps 243.58 -> 244.48): start (-17.4,-179.5) facing -x, body 243.93 -> 244.85.
More tests (`walk_test.py`, same build; body height logged every 250 ms, no deaths in any run):
- ramp (-13.3,-174.6) facing -y: 245.43 -> 246.64 in one smooth climb;
- uncovered short steps (-27.4,-175.6) facing -y: step-ups 243.58 -> 243.78 -> 243.99, no snag;
- ledge drop (-25.0,-178.3) facing -x: walked off, fell 1.3, landed on the 243.43 floor;
- koi pond (-31.2,-175.0) facing -y: walkway 241.53 -> pond floor 241.34 and back out to 241.52;
- ledge jump (-26.9,-178.3) facing -x onto the zen garden island (1.13 above the walkway): standing jump peaked about
  0.4 short and fell back. Crouch-jump untested: the input script has no stick-click (crouch) button.
Screenshots in the bright atrium are washed out (draft light on grey placeholders), so these rest on the logged heights.

### All stairs (2026-11-27, same build)

`find_stairs.py` lists every flight in reflection_030.ass (risers with treads above and below, nosing lips allowed, 1.6
headroom, 3+ step heights): 19 candidates, `C:\Programming\GitHub\OpenH3M\.local\reflection-rebuild\stairs.json`.
`walk_test.py` walked each from in front of its lowest step (results: `stair_results.txt` there).
- 13 real flights, all climbed to the top in one walk with no deaths: 0, 1 (243.12 -> 244.13), 2 (east, 243.12 -> 244.12),
  3, 4 (242.03 -> 243.08), 5 (241.18 -> 242.03, continued up the next flight), 6 (244.22 -> 244.93), 7 (south-east,
  243.62 -> 244.44), 8, 9 (-> 245.28), 10 (241.11 -> 241.74), 16 (245.28 -> 245.58), 17 (244.93 -> 245.28).
- 6 candidates are not stairs (screenshots and floor columns): 11, 12, 14, 15 are stepped pillar bases (player stands
  against the pillar); 13 and 18 are the tops of decorative beams/pillars 3.5-4 units above the floor (13 walked off the
  beam end; 18 started inside a pillar top and was killed and respawned).
No stairs lead above about 247.5; the upper walkways (about 250) are reached otherwise (lifts). BSPs 000 and 001 are not in
this build.

## Lifts and elevator (2026-11-27, Reflection_20261127_v8)

Reach places three `ivorytower_lift` crates (invisible phantom lifts) with `gravlift_air_duct` effect scenery, and one
`ivory_tower_elevator` machine (a paternoster: 4 open platforms on a 28-frame gear loop, 12 s; rises 5.15). Its three
"controls" are health stations, removed by the Reach rule.
- Stock first (shared Reach lift rule): the stock H3 permanent gravity lift at Reach's west lift bobbed the player between
  body heights 244.2 and 245.9 and never reached the 245.8 walkway (feet about 245.6), hands-off or steering toward it.
- So `make_lift.py` builds `levels\test\reflection\objects\reflection_lift`: Reach's two phantom boxes (up: 0.9 x 1.0,
  -0.28..3.58; out: 1.05 x 1.17, 3.24..4.51), Reach's up/out markers and Reach's phantom values (up: axis 6/4, direction
  9/6; out: axis 14/9, direction 4/2, latching disabled), invisible; JMS -> H3EK `tool render` / `tool physics`.
  Effects: stock H3 The Pit airlift effect scenery at Reach's three effect positions (`reach_lifts_to_h3.py`).
- Elevator: `import_elevator.py` (Foundry) and `export_elevator.py` (General-101 JMS + `device position.JMO`), H3EK
  render/collision/physics/model-animations, gear device machine (transition 12 s), Reach placement. The 360 converter
  needed its retail-only machine Collision Response default (0 = pause until crushed, Reach's own setting) in
  `tools\warlock-conversion\snapshot\tools\tag_metadata.py`.
Rides (walk_test.py, no deaths):
- west lift: walked in from the east, rose to 246.8, pushed south, landed on the walkway at 246.16 (floor 245.8);
- south-west lift: entrance is offset south (-182.85); rose to 246.6, pushed north, landed at 246.16;
- south-east lift: rose to 248.8, pushed east, landed at 247.64 (floor 247.28);
- elevator: standing at its base, a platform carried the player 243.18 -> 247.56 in about 4 s, then its sideways slide
  moved them 0.4 onto the upper landing, where they stayed (screenshot from the top floor inspected).
Open: elevator and lift materials are grey placeholders; Reach's elevator sounds not brought over.
(Both later done on the ho2h3 copy, v3 of 2026-11-28: Reach's elevator shaders and sounds.)

## Open items for the installed copy (consolidated 2026-12-11)

Everything still unfinished on Reflection_20261210_v1, gathered from the entries below. The user accepted this build on
2026-12-11 ("I'd say we're good. No further runs needed"); none of these is being worked on.

- Wall caps above the white corridor walls read black-grey where Reach shows olive (open since v13, 2026-11-28).
- Collision: only BSP 030 (the playable interior) has Bungie's collision built by the H3EK tool; BSPs 000 and 001 keep
  the converter's generated ramps.
- Water: Reach's own water draws black in Halo 3, so the ponds and running water are stock Halo 3 puddle material moving
  at Reach's speed and direction (`flowing_water.py`). A true conversion needs Halo 3 water geometry from the converter
  (tools\ho2h3 queue, "ho2h3 water").
- Sound: the elevator's Reach sounds and the stock Halo 3 water sounds are in the map but were never heard in a test
  (hidden test runs are muted).
- Tests: the 2026-12-10 rebuild was compared by screenshots only; the walk tests (stairs, ramp, pond, lifts, elevator)
  were last run on the 2026-11-28/29 builds. Never tested on an Xbox 360.
- Bullet/explosion mark squares: a PC-port fault (section below); the port fix is deployed. Still open from that
  investigation: the brute shot and rocket launcher marks, which the user saw clean, were not tested here, and nothing
  has been checked on an Xbox 360.
- Deliberate, not open: player shadows are off on this map (user 2026-11-29); Reach's duct effect left out.

## Installed (staged 2026-12-11): Reflection_20261210_v1

`C:\X360\OpenH3M\content\0000000000000000\4D5307E6\00000002\Reflection_20261210_v1`, content ID 1A76CC32964F4986085275724623EC634E7438D0, map ID 1756, replacing Reflection_20261129_v4 (deleted at once). Rebuilt and staged 2026-12-11 (user 2026-12-10 "Yes, rebuild them", after Installation 08's piece fixes): the same build with the four general ho2h3 fixes of 2026-12-05/10 (tools\ho2h3\README.md: ambient PRT packing, exact +1 vector components, DXT1 bump maps re-encoded as DXN by bump slot, Reach self-illumination); 68 bump textures re-encoded. Built by `.local\reflection-swap\build.sh` with REFLECTION_HO2H3_DLL set to the current tools\ho2h3 build (the script's default is still the 2026-11-29 copy, `.local\asset-tools\temp\ho2h3-swap`), so this build also carries every other tools\ho2h3 change since 2026-11-29. Checked on the PC port against the previous installed copy from three fixed camera spots (`C:\Programming\GitHub\OpenH3M\.local\rebuild-20261210\refl-sbs.png`, left old, right new): loads, same views, no fault seen; surface relief shows slightly more. No walk tests rerun and not tested on the Xbox 360 (user 2026-12-11: "I'd say we're good. No further runs needed").

## Staged (2026-11-28): the good copy with this collision

User 2026-11-28: keep the good-looking ho2h3 Reflection and put the collision fixes into it instead of finishing this
rebuild. Installed: `C:\X360\OpenH3M\content\0000000000000000\4D5307E6\00000002\Reflection_20261129_v4` (content ID
F30119F8673BD6EC84577095E11D987E73FAEC23, map ID 1756, guardian basis), replacing 20261129_v3 (7A3734F1...), v2 (463E27C9...), v1 (AF456ED5...), v15 (39602FDA...), v13 (01C02A70...) and v5 (29CD00A0...), which replaced this
rebuild's Reflection_20261127_v8.
v2 (same map as v1) has Bungie's own Reflection preview from the Reach 360 game (maps\images\m_52_ivory_tower.blf)
instead of an in-game capture with the weapon in view (user 2026-11-28).
- Built by `C:\Programming\GitHub\OpenH3M\.local\reflection-swap\build.sh`: the ho2h3 converter with BSP 030's collision taken
  from this rebuild's H3EK build (tools\ho2h3\CollSwap.cs and README), no generated ramps in 030, and the lifts and elevator
  built here, ported from the H3EK cache (`tool build-cache-file`) into a basis copy with Inject360 (its Havok user-data
  fix of 2026-11-28 was needed for the lifts' sideways push) and placed by map cfg lines; stock Halo 3 airlift effects;
  Reach's duct effect left out.
- Tests (PC port, walk_test.py, screenshots inspected, no deaths): all 13 stair flights within 0.03 of this rebuild's
  heights; ramp, koi pond; west lift (approach from y -166.68: from -166.88 the player catches the lift wing piece, as
  the earlier rebuild walk drifted north of it), south-west and south-east lifts landing at 246.16 / 246.16 / 247.64;
  elevator 243.0 -> 247.5 and onto the landing. East stairs and west lift re-run on the installed game in place.
- v3 (user 2026-11-28, "the proper elevator"): the elevator's render model points at Reach's own elevator shaders as
  converted in the map (stone_trim_zen_dark, m52_bamboo_veneer_floor_zen, metal_scratched; m30_metal_grate_circular via a
  cfg "convert" line). Reach's fifth, marble_flooring_subfloor (shader_custom), is missing from the Halo Online package
  (its elevator has shaders\invalid there): Reflection's marble_zen_floor_grey instead. Sounds: Reach's frame event list
  (5 sounds, 20 events on four audio markers) written into the H3 animation graph (`elevator_sounds.py`); the sound data
  copied unchanged from the Reach 360 map by Inject360 --sound-donor. Ride re-tested (243.0 -> 247.5, landing); surfaces
  checked on screenshots; sound not heard by me (no audio check in the test runs).
- 2026-11-29, fourth pass (user on v3: "why are the buildings down so low?" - Halo 2 shows them a little taller than
  the playable area):
  - A Halo 3 sky is scenery fixed in the world, not drawn around the camera. The model had been built around the
    world origin while Reflection's rooms are at about (-27,-178,246), so the player looked down on the skyline from
    246 units above its centre (and this, not a near clip, is why the x1.8 skyline of v15 was "not drawn").
    `make_h2_sky.py` now moves the whole model to REFLECTION_CENTRE and uses skyline scale x1.3 (near Halo 2's true
    size): towers 32-91 units out, tops at z 282 (rooms reach about 260), cloud sheet at 230, fade sheets 236-143.
  - Views on the candidate staged as v4: west and east windows show tall towers with panel seams and sky between;
    look-down from the west window shows the fade. NOT re-run on this build (the user took the game to check it):
    shadow spot, movement tests, installed copy in place. Only the sky model changed since v3, which passed them.
- 2026-11-29, third pass (user on v2: "still needs the correct fade" - the towers met the cloud floor at a hard edge):
  - `make_h2_sky.py` adds 32 horizontal cloud-coloured sheets under the camera (40 to 381 units down, each 9% opaque,
    soft-edged `fog_layer` bitmap): the deeper a point on a tower, the more sheets between it and the eye. 12 sheets
    at 20% showed as steps. Checked looking down from right at the west window (-43.0,-180.6,246.3).
  - The dark band at the horizon above the bright floor is Halo 2's own: the bowl (ivory_sky) is mapped polar, its
    horizon ring on the texture's dark rim (cream only around azimuth -152 degrees) and its floor on the cream
    middle. Not reproduced: the Halo 2 sky shaders' alpha_blend_tint (0.37,0.38,0.47), whose effect is unverified.
  - Tests on the candidate staged as Reflection_20261129_v3: no shadow; stairs 244.48, ramp, pond, lift 246.16,
    elevator 247.50, no deaths. The installed copy was NOT re-run in place (the user needed the game).
- 2026-11-29, second pass (user play test of Reflection_20261129_v1: sky rejected - "not on parity with H2 Ivory
  Tower": muddy, buildings without textures, no fade to clouds at the bottom; shadow and elevator accepted):
  - Muddy, cause 1: the map still carried Reach's atmosphere (sky_atm_parameters) for Reach's own backdrop; it fogged
    the Halo 2 dome and buildings to grey. Halo 2's own fog there is 10% at most (cyclotron.sky: density 0.1, 7-100
    units). build.sh zeroes the scattering terms (Rayleigh/Mie multipliers and the precomputed betas).
  - Muddy, cause 2: the window glass (glass_zen_cheap family). Reach fades it out head-on (opacity fresnel 1/3/0);
    Halo 3 has no view-angle opacity, so its constant alpha drew a patterned film over the whole view. Shown by a test
    build with the panes on the invisible shader. Base-map alpha scaled to the head-on case (`glass_head_on_alpha.py`,
    83 -> 17 of 255), diffuse 10 -> 1.5 (`reach_glass_shaders.py`).
  - Buildings: Halo 2 draws them with tex_bump shaders whose visible panel seams come from the bump map lit by the
    sun through the lightmap (values: `ho2h3`-style inventory, .local
eflection-swap\h2sky\shader-inventory.json).
    A Halo 3 sky object has no lightmap, so that look is baked into self-lit textures, a sun-facing and a shaded
    version per material (`bake_h2_prelit.py`); `make_h2_sky.py` picks one per face from Halo 2's sun (yaw 150,
    pitch 40). The earlier plan gave the main building material a plain placeholder texture.
  - Fade to clouds: Halo 2's ivory_sky is an opaque shallow bowl under the camera, not a glow (it was 35% additive,
    nearly invisible). Opaque now; the mirrored-dome stopgap is removed. Skyline scale x12 (300-840 units) keeps
    Halo 2's layer order: buildings and the cloud sheet (with its holes at the buildings) in front of the bowl; at
    x72 the bowl cut the buildings off just under the horizon. The dark-metal slabs added on 2026-11-28 are out again
    (they hung above the cloud floor).
  - Tests on the staged build (Reflection_20261129_v2): west and east window views inspected (towers with louvres and
    panel seams, cloud above, cloud floor below, clear glass); no shadow at the top-floor spot; waterfall panel present;
    east stairs 244.48, ramp 246.64, pond, west lift 246.16, elevator 247.50, no deaths; installed copy re-run in
    place (west window, stairs). The east side has fewer towers than the west (Halo 2's skyline is not even all round).
- 2026-11-29 (user play test of v15: a huge low-angle player shadow indoors; no visible sky change, void below the
  horizon, no buildings; elevator materials wrong):
  - Player shadow. User: "Don't weaken lighting, disable shadows on this map" (the player's own first). Reflection's
    light probes are more one-directional than stock maps (dominant/ambient median 1.66 against Guardian 1.22,
    `ho2h3 lmprobe`) and the light is low, hence the long shadow. What removed it: the performance throttles'
    flag bit 2 "disable first person shadow" (stock split-screen rows have it), set on every row, with max shadow
    casting objects 0, and Reflection's scenario pointed at the throttles tag (perf globals\default; it named none).
    Set by build.sh with `ReachPort set` (new: "=|n" ORs into a flags field; field names with " / "). Did NOT remove
    it, each checked on a screenshot: object flag "does not cast shadow" on all 242 object definitions; "lightmap
    shadow mode = never" on bipeds, weapons, equipment; max shadow casting objects 0 alone. Lighting data unchanged.
    Check spots (benchmark points): corridor (-27.2,-176.0,243.6) yaw -2.0, the shadow shows right of the weapon;
    top floor (-25.6,-185.6,247.7) yaw -2.6 looking down, a full silhouette on the wall at left.
  - Sky. None of the x1.8 skyline (45-126 units) was drawn in game; my v15 note of "a building" was the window glass.
    Skyline now x72 (1,800-5,000 units, inside the dome): buildings show out the west and east windows. The dome is
    mirrored below the horizon with its horizon colour, so no void shows between the haze band and the cloud sheet.
  - Elevator, against the user's Reach (MCC) screenshot: the whole platform is dark metal. The grate's reflection is
    Reach's fixed dim cube map; the stock template that fits uses the dynamic reflection, which washed it out white:
    environment contribution x0.1. metal_scratched (the strips between the grates) had been given a template with no
    reflection and drew near black, reading as gaps: stock template _0_0_0_1_1_2_0_0_0_0 (dynamic), contribution
    x0.12. The sides (Reach's marble_flooring_subfloor, dark granite, not in the Halo Online package) use
    stone_trim_zen_dark instead of the white marble_zen_floor_grey.
  - The top landing ("half missing"): the level geometry around it matches Reach's source triangle for triangle
    (`region_compare.py`); the user checked Reach in MCC: it is one-sided there too. Closed.
  - Tests on the staged build (Reflection_20261129_v1): east stairs 244.48, ramp 246.64, pond, west lift 246.16, elevator
    247.50, no deaths; shadow and sky views inspected; installed copy re-run in place (stairs, top-floor shadow spot).
  - CollSwap portal-plane bug reported by the Penance session: Reflection is not affected (`ho2h3 viscompare`: 0 of 34
    portals differ).
- v14/v15 (user 2026-11-28 play test of v13: the waterfall at the rocket launcher missing; sky with no floor and no
  Ivory Tower buildings):
  - The waterfall is a waterfall_zen sheet at (-27.2,-180.0) whose Reach motion is the specular mask's downward scroll;
    map cfg `anim_retarget` moves that scroll onto the bump maps, so the reflection slides down it (47% of its pixels
    change between two frames 5 s apart, against 5% on v13).
  - Sky (`make_h2_sky.py`): Halo 2 scales a sky by its tag's render model scale (cyclotron 150), but Ivory Tower's export
    is ~100x Headlong's, so x150 went past Halo 3's far plane (v14 sky black). x2.45 puts the dome near 8,500 units like
    Tombstone's and Headlong's; the skyline x1.8 (45-126 units, inside the haze, outside the walls); the level's
    ground plane and dark-metal exterior beyond 25 units added (shaders in reflection_sky_shaders.py, ground texture
    via h2_bitmaps_to_h3.py). West windows show clouds and a building; the east view is mostly haze.
  - Tests on v15: east stairs, ramp, pond, west lift 246.16, elevator 243.04->247.50, no deaths; installed copy loads.
  - Open after v15: see the 2026-11-29 entry above.
- v6-v13 (user 2026-11-28, against a Reach screenshot: no running water; carved pillars and wall caps black):
  - Running water: Reach's water surfaces stay on the stock Halo 3 puddle (Reach water drew black, 2026-11-23), but as
    copies whose ripples move at Reach's own size, direction and speed (`flowing_water.py`, over the kit placeholders
    water_fountain_zen / water_koi_ponds_zen, ported by basis.sh). Read with ho2h3 `animprobe`.
  - waterfall_zen is the corridor/atrium marble floor with running water on it (scrolling height map and reflection mask).
    Map cfg `template` puts it on a stock simple-parallax Cook-Torrance template so the height-map scroll drives;
    the only stock template with the mask also alpha-tests and drew the floor see-through (v9-v11), so no mask and the
    reflection scaled by the mask's measured average (0.17, cfg `real_scale`).
  - Reach-only material models (13/14, 104 shaders) fell to diffuse_only with no reflection; map cfg
    `reach_material_model cook_torrance` keeps Reach's specular/reflection terms. The carved pillars' gold is their
    reflection (the carving texture's colour is dark marble under Reach's own blend), so they read gold again; at Reach's
    strength on Halo 3's dynamic reflection they glowed white, so x0.1 (cfg real_scale).
  - Water sounds: stock Halo 3 sound scenery (Valhalla brook and creek, Deadlock lapping water) for Reach's 8 water sound
    objects (cfg `object ssce:`); construct.map is not a donor (it holds a Sword Base test build). Not heard by me.
  - Tests on v13: corridor screenshot vs Reach; east stairs 243.42->244.48, ramp ->246.64, pond, west lift landing 246.16,
    elevator 243.18->247.50, no deaths; the installed copy loaded in place. Still open: the wall caps above the white
    corridor walls read black-grey where Reach shows olive.
- v4/v5 (user 2026-11-28: "reuse Halo 2's Ivory Tower's non-playable area", keep the interior's look, "port Reach's
  [glass] shader proper"):
  - Sky: Halo 2 Ivory Tower's sky (H2EK extract-render-data: dome, haze band, clouds, moon) plus the distant render-only
    skyline of its level (H2EK extract-structure-data, materials flagged '!(' and its cloud sheet: 894 triangles), merged
    by `make_h2_sky.py` around Halo 2's building centre; ten self-lit materials at moderate intensity
    (`reflection_sky_shaders.py`, Tombstone's sky recipe), so nothing outside needs light or can bloom. H3EK render +
    Tombstone's sky.model/.scenery, ported into the basis; cfg substitutes it for Reach's sky_bright_hazy.
  - Only the playable BSP 030 is converted (`HO2H3_KEEP_BSPS=1`, tools\ho2h3\DropBsps.cs): Reach's outer city BSPs 000/001
    are neither loaded nor drawn. Their glowing backdrop material (background_reflection_mountains on a white fallback
    template) was the window glare. The interior keeps its own baked lighting, unchanged.
  - Glass: Reach's six m52 glass shaders' own values read from the HREK tags (`reach_glass_inventory.py`; the constant
    functions decoded from the tag files' 'adgt' data) and built as Halo 3 shaders (`reach_glass_shaders.py`: albedo x
    detail, material, dynamic environment reflection, alpha blend), over the kit's grey placeholders of the same names,
    ported into the basis and substituted for the rmgl materials. Not in Halo 3: Reach's view-angle opacity; Reach's
    normal-map bumps left out (`bump-src` kept for a later pass).
  - Tests (v4, single-BSP build): east stairs, ramp, pond, west lift, elevator, east view as before, no deaths; west and
    atrium windows show Halo 2's sky through clear glass (screenshots).
- Open: BSPs 000/001 keep the converter's ramps
  (no H3EK build of them); not tested on the Xbox 360.

## Blast-mark / bullet-mark squares (2026-11-29..30): a PC-port rendering fault, not map data

User report: explosion and bullet marks draw as bright straight-edged squares on converted maps ("all surfaces"), not on
stock maps (Last Resort, brute shot and rockets). Outcome: the map data is not at fault; nothing in the conversion was
changed for it, and Reflection_20261129_v4 stays staged.

- Cause: the PC port (`C:\Programming\GitHub\OpenH3M\halo3mp\src\halo3mp_app.h`, OnPreSetup) forces
  `gamma_render_target_as_unorm16=false` ("the 16-bit host representation washes Halo 3's gamma render targets to white
  on RTV"). Halo 3's albedo buffer is a k_8_8_8_8_GAMMA target; in the 8-bit path the port converts each pixel shader
  output to PWL gamma and lets the host blend in gamma space (the console blends such targets in linear space). Decals
  are blended into that buffer raw. A double-multiply decal (template `_x_4_...`) writes its neutral 0.5, which becomes
  0.753, so the blend 2*src*dst multiplies the albedo by 1.5 across the whole decal quad: R/G clip to 255 and the
  surface detail goes flat ("card"). Multiply decals (neutral 1.0) and alpha-blend decals (neutral alpha 0) keep their
  edges, which is why scorches and wood bullet holes have no square.
- Measured (RenderDoc frame of Reflection v4 in the installed Spartan.exe, fresh grenade on the top-floor wood):
  double-multiply draw `DstCol*src + SrcCol*dst`, system flags 0x7d8 (ConvertColor0ToGamma set), texture
  impact_*_explosion 256x256 DXN, fetch sign unsigned; albedo before -> after at the quad edge 255,194,86 -> 255,255,127
  (x1.48), centre x0.8. Stock Guardian frame: same shader hashes (b66e5312.. / d59881d6..), same flags, same fetch
  format. Stock Valhalla, rifle burst into the ground (tough_terrain -> double-multiply bullet decal): the same bright
  square (`C:\Programming\GitHub\OpenH3M\.local\reflection-swap\decal-evidence\stock_valhalla_bullets_in_ground.png`).
- Stock Guardian, one frag grenade on the metal floor by the first doorway, same view with and without the grenade:
  the same pale straight-edged square with the scorch inside
  (`C:\Programming\GitHub\OpenH3M\.local\reflection-swap\decal-evidence\stock_guardian_grenade_top_without_bottom_with.png`).
  Earlier "stock Guardian is clean" notes in this investigation were invalid: the grenade's marks were out of view.
- Which hits show it depends on the surface's global material. Bullets are double-multiply on brittle, default, hard,
  hard_terrain_ice, soft, soft_terrain_snow, tough_terrain; alpha blend or pre-multiplied on hard_metal,
  hard_metal_thin, hard_terrain_concrete, tough_organic_wood, tough_terrain_mud. Explosions add a double-multiply decal
  on hard_metal(_thin), hard_terrain, tough_terrain, snow, sand. Stock Guardian is 49 of 69 hard_metal_solid_for (bullets
  clean, grenades square). Reflection's surfaces are typed specifically, not generically (of 100: 10
  tough_terrain_woodfloor, 10 brittle_glass_thick, 9 hard_metal_solid, 8 hard_terrain_stone, 7 hard_terrain_concrete, ...,
  one plain "hard" wall); its wood floors are a terrain subtype, so bullets there lay the double-multiply kind.
- Ruled out with data: decal systems, `rmdf shaders\decal`, decal templates and bitmap tags identical to stock; resource
  control data identical for all 1034 shared bitmaps; both data pages of the decal bitmaps reachable and byte-identical;
  blend states correct (the scorch is drawn multiply); specular-mask source (59 materials switched, no change).
- Not the cause but observed: in Reflection the decal bitmaps are bound without their full-resolution level
  (mip_min_level 1, base address = mip address); in stock Guardian with it. Not followed up.
- 2026-11-30, later: the user had the port fix made and deployed for their own test (record:
  `C:\Programming\GitHub\OpenH3M\halo3mp\BUILD.md`, section "Gamma render targets"). Before that it was
  PARKED (user, 2026-11-30) until tested on an actual Xbox 360. The user saw no squares with a brute shot and a rocket
  launcher on multiple stock maps; those weapons were not tested in this investigation (frag grenade on Guardian and
  rifle on Valhalla were), so that difference is open. No port change is to be made before the console result.
- If the port is confirmed as the cause, the fix belongs there: make blending on gamma targets linear (repair the unorm16 path, or correct multiply-type
  blends in the 8-bit path). Untested: a run with `--gamma_render_target_as_unorm16=true` played at full speed but the
  guest-output capture wrote no pictures. Not checked on the Xbox 360 (expected clean there).
- Method (reusable): `C:\Programming\GitHub\OpenH3M\.local\reflection-swap\rdoc\` holds the unattended RenderDoc rig
  (run_pc_port_rdoc.py --rdoc, trigger.py, analyze.py, all on the hidden desktop). A full guest frame is only captured
  with `--d3d12_submit_on_primary_buffer_end=false`, and then in roughly one capture out of three; texture contents are
  not stored (bindless), so read values from target dumps and constant buffers.

## Open (the full HREK rebuild route only; set aside 2026-11-28 for the ho2h3 copy, see "Open items" above)

- Materials: test builds use stock grey placeholders (`placeholder_shaders.py`) under each Reach name; Reach shaders to translate (Battle Canyon process,
  REACH-CONVERSION-PROCESS.md section 3). Sky is a stand-in (Guardian's).
- BSPs 000 (city background) and 001 not exported yet; Reach seams dropped (H3 loads BSPs without seams).
- 333 Reach convex physics proxies not used (H3 builds instance physics from collision).
- Water surfaces exported as geometry; their H3 water shader is still to be made.

## Glass check (2026-12-01)
The shared converter's new Reach glass conversion (cfg glass_shader, tools\ho2h3\README.md Glass) does not change the
installed Reflection: its build (.local
eflection-swap
eflection_swap.cfg) already replaces all six m52 Reach glass
shaders with Halo 3 shaders built from Reach's values (reach_glass_shaders.py, 2026-11-28/29, tuned after the user's
play test); its log shows no frosted side_hall_glass03 substitute. Not rebuilt.
