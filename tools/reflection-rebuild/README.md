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

## Staged (2026-11-28): the good copy with this collision

User 2026-11-28: keep the good-looking ho2h3 Reflection and put the collision fixes into it instead of finishing this
rebuild. Installed: `C:\X360\OpenH3M\content\0000000000000000\4D5307E6\00000002\Reflection_20261128_v3` (content ID
A7C840F33C36C47DA851F57BC0B4DD3BD703839D, map ID 1756, guardian basis), replacing this rebuild's Reflection_20261127_v8.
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
- Open: BSPs 000/001 keep the converter's ramps
  (no H3EK build of them); not tested on the Xbox 360.

## Open

- Materials: test builds use stock grey placeholders (`placeholder_shaders.py`) under each Reach name; Reach shaders to translate (Battle Canyon process,
  REACH-CONVERSION-PROCESS.md section 3). Sky is a stand-in (Guardian's).
- BSPs 000 (city background) and 001 not exported yet; Reach seams dropped (H3 loads BSPs without seams).
- 333 Reach convex physics proxies not used (H3 builds instance physics from collision).
- Water surfaces exported as geometry; their H3 water shader is still to be made.
