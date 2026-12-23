# Spartan Advanced Forge (clean-room)

Advanced Forge editing in Forge on every map (user 2026-12-22; until then only Forge Gulch, Forge Cove,
Installation 08 and stock Sandbox). It covers every scenery and crate piece whichever menu it is listed
under: maps with many pieces spread them over Scenery, Teleporters and Goals. Written only from the
clean-room specification `tools/h4-forge/ADVANCED-FORGE.md` (sections in `tools/h4-forge/spec/`). It
contains no Halo 4 program code, no Halo 4 data and no Halo 4 shaders or textures. Saved layouts are
ordinary Halo 3 map variants: every editor value is transient and discarded on release.

Replaces the previous implementation (recompiled Halo 4 functions fed by a Halo 4 program image and
data pack), kept for rollback, outside the build, in `halo3mp/rollback/h4-bridge-advanced-forge/`.

## Files

| File | Role |
| --- | --- |
| `forge_core.h/.cpp` | The behaviour: input shaping, rotation and snap, hold distance, held update, magnets (search, score, align), soft-ceiling contact selection, keyframe body drive, monitor camera follow and obstruction smoothing, physics state table, coordinate panel, spawn pull. Plain host values only. |
| `forge_magnets.cpp` | Per-piece magnet tables in source code (1872 magnets, 288 sets), generated from spec 06 section 7, the generator's measured sets and `derived_magnets.py`. Bound by Forge palette name and model size. |
| `forge_piece_names.cpp/.h` | Reads the names and model sizes of a map's Forge pieces from the map file the game loaded (stock maps folder or installed package). |
| `forge_marker_material.cpp/.h` | Our own marker look (spec 07): procedural plasma ring + ray burst particles, world-size, distance fades, depth-tested. Compiled at start-up with D3DCompile. |
| `forge_native_tick.cpp` | Halo 3's own Forge per-player update (copied from Spartan's recompiled Halo 3 code) with a hand-off at its held block. |
| `../advanced_forge.cpp` | Halo 3 integration: reads the world into the core, applies results through Halo 3 services. |
| `../advanced_forge_menu.inl` | Rows added to Halo 3's Item Properties screen. |

Generators (`halo3mp/tools/forge/`): `generate_magnet_tables.py` (spec 06 + `palettes.json` ->
`forge_magnets.cpp`), `extract_palettes.py` (installed LIVE packages -> `palettes.json`),
`generate_native_tick.py` (recompiled Halo 3 -> `forge_native_tick.cpp`), `test_forge_core.cpp`
(standalone checks against the spec's own sample values).

Magnets are matched to pieces by name when a map starts (2026-12-21): the object numbers used before change
whenever a map is rebuilt, and Installation 08's rebuild had left all 97 of its sets on the wrong piece or none.
A rebuilt map needs nothing. Re-run `extract_palettes.py` and `generate_magnet_tables.py` only when pieces are
added, renamed or reshaped: the generator refuses a piece whose model bounds differ from its spec table's. The
game log says how many pieces of the map got magnets. A set is used only when the piece's model size is the one
the set was made for (within 0.02): Foundation and Relic use the names `sand_block_flat` / `sand_scaffold` for
other shapes, and those get none.

`derived_magnets.py` (2026-12-22) holds the sets for the other maps: Awash's and Impacted's `fi_*` pieces (the
matching `ff_*` set turned and moved onto the piece's own collision planes), their station corridors (one floor and
one roof magnet per opening) and Halo 3's own Foundry-style walls, crates, corners, ramps and containers. Without
magnets, but with every other feature: rocks, terrain, whole buildings and pillars, small props, light doors, game
markers.

Renderer change: `halo3mp/patches/rexglue-sdk-scene-marker-forge.patch` (world-size marker sprites,
depth coverage when no depth clear is recorded, repeated same-camera token keeps its snapshot).

## Controls (Halo 3's own buttons, as tested)

A grabs/drops; right trigger held = manipulate (right stick rotates yaw/pitch, left stick forward
pulls the piece closer, sideways rolls); without the trigger the left stick moves the piece and the
right stick turns the view. X on a piece opens Item Properties with the added rows: Physics, Magnets,
Magnet Strength, Rotation Snap, and (while the piece is held) X, Y, Z, Pitch, Yaw, Roll. Magnets and
rotation snap start off (spec). Building pieces start as Fixed, so they
stay where they are let go (user 2026-12-22; Halo 4 starts every piece as Normal, spec 04 R6.3). Loose props
(barrels, fusion coils, pallets) and game markers (teleporters, flags, hills, spawns) start as Normal and drop. A mode chosen in the menu stays with the piece for the session. The player's Halo 3
stick layout and look inversion apply while holding (spec 04 1.2 stage C).

## Ravine map values (spec 03/04/05 "Ravine values", in `forge::ravine`)

- Sticks: Ravine dead zones (4095 per axis, then 4095 radial) and the two response curves are applied
  to the raw controller sticks (recorded as Halo 3's poll passes them to its own dead-zone routine,
  which is left unchanged for everything else). Right stick gets the square-to-circle correction.
  Triggers carry no dead zone or curve; Halo 3's trigger analog is used.
- Camera obstruction rays: row 27 lets every object kind block (crates, scenery, machines, items,
  units, vehicles, projectiles) plus front-facing structure surfaces; invisible walls and bullet-only
  surfaces would not block in Halo 4, but which Halo 3 surfaces those are is per-material (spec R9).
- Aim ray: Ravine's held pieces sit on layers the aim ray sees, so the held piece is not excluded.
- Creation uses Halo 3's own clearance search after the spec's pull toward the player. It is the
  algorithm of spec 03 5.3 (the same 18 directions, a sphere probe of the definition radius, four doubling
  attempts, first acceptable candidate wins); Halo 3 tries directions 2-12 in a different order, which shows
  only when the requested point is blocked sideways. `ravine::kSpawnHeightOffset` is unused: Halo 3 reads
  its own scenario value. New pieces are requested at the editor's aim point (reach max(hold distance,
  7.5)), not Halo 3's 5.0.

## Behaviour settled by the 2026-11-29 audit and the spec's Round 6 (code of 2026-11-30)

Audit reports: `C:/Programming/GitHub/OpenH3M/.local/forge-tests/audit/` (`AUDIT-SUMMARY.md` first).

- A held Normal or Fixed piece passes through other placed Forge pieces and still collides with the
  level (spec 01 5.5, 04 4.3, Round 6). Halo 3 has no collision layer that separates the level from
  fixed pieces, so the pair is refused in Halo 3's own body-pair helper (`sub_82273B80`, one caller):
  when one body belongs to a held piece and the other to a placed crate/scenery object of the map
  variant, the answer is "do not collide". Only a return value changes. Every change of the held state
  rebuilds the piece's bodies, which makes Havok ask again. Weapons, vehicles and bipeds stay solid to it.
- These are Halo 4's behaviour, confirmed by the spec owner, and are kept: the camera settles a little
  closer on each re-grab (hold distance is measured to the surface that was aimed at, along the
  monitor's level forward; Halo 3's free-flying monitor carries a pitched forward until our follow has
  flattened it, so the grab flattens it itself); a yaw/pitch value left in the sticks is applied for one tick when the trigger
  is next pressed; sideways movement slows as the view pitches (the facing's x/y are used unnormalised);
  rotation turns the piece about its origin, so an off-centre piece swings.
- A piece that settles is deleted only when it is completely outside the world or its origin is outside
  the safe zone (spec 04 4.6). Halo 3's own extra rule (settled touching a soft-kill surface) is switched
  off for pieces released through Advanced Forge; each deletion is logged with its reason.
- Boost multiplies movement only while the monitor's boost is enabled (Halo 3 unit flag), as in Halo 3's
  own movers.
- A piece our drive cannot move (no physics body in the world, or a body Halo 3 keeps fixed: spawn points,
  goal markers) and a monitor without a drivable body are left, whole, to Halo 3's own holding.
- One internal error no longer switches the feature off until restart: the hold is cleaned up at the next
  Forge tick and the feature re-arms at the next grab, at most three times per map load. Hooks that run
  underneath Halo 3's own frames never throw.
- While a piece is held its map-variant record follows it every tick (Halo 3's own record routines, as
  the stock held block does), so a save or round end while holding stores the current place. Stock's
  "serialize when manipulation stops" is not run (it re-seated the body and zeroed the drive's velocities).
- Scratch stack frames for native calls are checked against the thread's guest stack limit.
- Trace (`halo3mp_advanced_forge_trace`): every held tick logs `held:` (command, the body's actual pose,
  chosen magnet pair and the gap left, velocities, contact, pass-through) and `monitor:` (origin, eye,
  view, camera history, input state); `grab detail:`, `pass-through:`, `settle check:` and deletions too.

Open on Halo 4's side (spec silent or undetermined): whether gravity acts on a held dynamic piece (here
it does not, a side effect of the drive); whether a piece switched to Normal from the menu while nobody
holds it wakes and falls at once (here it stays asleep until touched or grabbed, as Halo 3 re-adds a
resting body); settle conditions beyond the two above.

## Choices and limits to review

- Auto-turn (ours, not Halo 4's; user 2026-12-22: pieces "should snap like legos and be flush"). Halo 4 only slides a
  held piece onto a magnet and never turns it (spec 01 4.2), so pieces standing at an angle met at one magnet and left a
  wedge. `MagnetStep` finds Halo 4's candidate piece, then `FindJoin` looks at every pair of magnets in reach in every
  orientation that lines the pieces up (the target's axes, or two magnets face to face) up to 44 degrees from the
  player's angle, just under the 45 degrees at which a lagging piece stops snapping. The smallest turn wins; at that
  turn the nearest to the piece's real position, where a join at one place only counts as farther, and so does one that
  pushes the two model boxes into each other. Nothing lined up within 44 degrees = no snap, never a crooked one.
  With Rotation Snap in use, once the player has turned the piece, their step decides: the turn must stay under half
  the step, and beyond that the piece only slides as in Halo 4. Only that tick's submission is turned; the player's own
  angle is kept, so pulling away gives it back. Magnets off = no turn.
- Magnets apply to Forge scenery pieces; Halo 3 builds the Forge blocks as crate-type objects, so
  scenery and crate pieces with a table carry magnets. Weapons, vehicles etc. never do.
- Scenery only (user decision 2026-11-30): Advanced Forge applies to scenery pieces and nothing else.
  Weapons, vehicles and equipment keep stock Halo 3 holding, although Halo 4 runs the same held update for
  them (spec 02 Round 6). Halo 3 builds its Forge scenery as scenery- and crate-type objects, so those two
  object types are the gate. Void lists part of its scenery under a second palette category to make it all
  fit; those pieces are scenery like the rest (they are bound by object name, whatever menu shows them).
  The design study for the other object types,
  `C:/Programming/GitHub/OpenH3M/.local/forge-tests/audit/weapons-vehicles.md`, is reference only.
- Void (user 2026-11-28): every Advanced Forge feature, and magnets on 97 of its 108 building pieces across
  its Scenery, Teleporters and Goals menus (`extract_palettes.py` reads all three). 37 are the pieces it
  shares with Gulch/Cove; 49 use spec tables through `VOID_NAMES` in the generator (Void object name ->
  spec piece, e.g. ff_plat_2x2 -> "Block, 2x2"; each piece's model bounds equal the spec's "Our bounds"
  within 0.01); 11 have no spec table and are derived from Void's own collision geometry by the spec 06
  rules (`AUTHORED` in the generator, each with its measured basis): Block 1x1, Block 3x3 Tall, Block 4x4
  Short, Block 5x5 Flat, Window, Door Double, Wall Corner, Ramp 2x2 Steep, Bridge Diagonal Small, Tunnel
  Short, Platform Large. Every derived magnet is on the collision surface except the wall cap tops (0.075,
  where the construction planes meet) and Platform Large's four pedestal feet (virtual mid-edge points 0.5
  from the corner legs, as Bunker Stair #9). No magnets: rocks and the grid (U10), Sniper Nest and Glass
  Sail (user decision, U10). Game markers and teleporters are not building pieces.
- Sandbox (stock map 730, user 2026-11-29, code only, the map is unchanged): every Advanced Forge feature, and
  magnets on its 44 hand-modelled building pieces plus the Man Cannon (spec table; the same stock object as
  Forge Gulch's). No spec table fits Halo 3's own pieces, so each set is derived from the piece's collision
  in the stock sandbox.map by the spec 06 rules, on its measured construction planes (the pieces are not
  grid-exact or centred); `SANDBOX_AUTHORED` in the generator gives each piece's measured basis. Checked by
  measurement (`.local/forge-tests/sandbox-magnets/check.py`, `joins.py`): distance of each magnet to the
  collision surface, and simulated joins of two copies of every piece (side by side and stacked) measured on
  the meshes: flush within 0.03 except where a piece's bulging trim overlaps by up to 0.06 and where two tiers
  of one joint (door foot/mid-post, tunnel floor/roof, bridge deck/lower reference, pyramid lip) are paired
  with each other, as in Halo 4's own door, tunnel and bridge sets. `extract_palettes.py` reads the stock map
  from the shared game folder.
- Forge Gulch has magnets on 50 pieces and Forge Cove on 89 (packages of 2026-12-12; every added piece's model
  bounds equal its spec table's within 0.001), Installation 08 on 99 (its Man Cannon included). None on Installation 08's
  terrain pieces, which like rocks have no flat joining faces.
- Spec 06's user decision asks for re-deriving Arena Window #1/#15 and eight numerically checked
  pieces from our mesh; positions are currently the spec's audited values (no mesh extraction yet).
- Coordinate panel follows the spec literally: a commit rewrites the whole orientation from whole
  degrees and positions on the 0.1 grid, and the held update lets the target lead the piece by at
  most 0.5 units per tick, so a large typed jump travels only that far.
- The looping marker sound (spec 07 Q9) and Halo 4's exposure/bloom (Q7) are not reproduced.
- Magnet Strength labels (Lowest .. Highest) are ours; Halo 4's labels were not in the spec.

## Proof

Standalone: `tools/forge/test_forge_core.cpp` checks the core against the spec's own numbers (pitch
curve hex samples, stick curve table, dead zones, Euler/quaternion conventions, rule D, rotation rate,
snap at the half step, movement speed and precision, lead cap, bounds, magnet snap / pull-away /
snap range / 45-degree rule, input shaping, monitor follow, camera obstruction smoothing, physics
table, coordinate rounding).

In game (hidden runs, `run_pc_port.py --installed C:/X360/OpenH3M --forge`, evidence in
`C:/Programming/GitHub/OpenH3M/.local/forge-tests/`): `p3-pullaway` (snap to the exact magnet, then
stick past half releases it, piece moves 3.5 units and stays), `p4-snap-phased` (90-degree snap, Phased
held = keyframed, drop = frozen without settling), `p5-normal` (Normal drop settles, dequeued, kept),
`p6-gulch` (snap and pull-away on Forge Gulch), `r15-markers` (markers drawn), `r18-coords` (X row
live in 0.1 steps), `e4-underground` and `v1-delete` (a piece dropped below the ground settles outside the playable
space and is deleted; on screen the budget refunds one piece and the palette count returns to 49 of
50), `e5-obstruct` and `v2-obstruct` (focus outside the level: obstruction rays from the piece toward
the player hit rocks, the clear fraction falls to about 0.78 and the screenshots one second apart show
the camera jump about 1.4 units closer, then hold), `s7-walls` (hidden `--build` run with its own save
folder: two Wall 2x2 snapped exactly 2.00 apart and saved with Halo 3's Save As New Map; saved 2.01
apart) and `s8-reload` (the saved layout chosen from the map list loads with both walls; the grabbed
wall reads exactly the saved position). Save precision: Halo 3 stores each position axis as one of
65,535 steps across the map variant's world bounds. Forge Cove's bounds are about 12 km wide, so a
step is about 18 cm across and 2 cm vertically. `v3-stock-save` (Advanced Forge switched off) lands
on the same grid as `s7-walls`, so the rounding is Halo 3's, not ours; snapped seams can open by up
to one step after a reload (user 2026-11-27: accepted, map bounds left as they are). The code never
writes the map variant directly: while a piece is held its record is updated through Halo 3's own
record routines (see above); every other write is a Halo 3 runtime field after the variant block.

The runs above predate the 2026-11-30 code (audit batch and Round 6). That code has two hidden runs on
stock Sandbox with the per-tick trace (`C:/Programming/GitHub/OpenH3M/.local/forge-tests/`), screenshots
looked at:

- `ab1-main`: a new piece is requested 7.5 from the eye; held, moved left and forward, turned 204 degrees
  with the trigger, then moved back: the body follows the command within 0.001 after each move, with no
  jump after turning. Item Properties shows Physics (then Normal by default) set to Fixed; released, the piece
  is frozen where it is (state 3), judged once, kept. `pass-through:` lines: the held piece ignored a
  placed object. Halo 3's input suppression reads true exactly while the palette or Item Properties is
  open. No failure lines.
- `ab2-magnets`: grab distance measured on the level monitor forward (6.95, was 7.5 on the pitched one).
  A second wall placed beside the first with Magnets on: the gap between the chosen magnets falls from
  0.10 to 0.00002 in about a second and the walls sit flush. Turning the held wall 51 degrees while
  snapped keeps the gap under 0.03 and the wall passes through the placed one (before: stalled 0.26
  short). Stick past half releases the snap and the piece moves 4.5 away. Dropped in Normal it falls
  5.2, settles and is kept.

Not exercised in a game run: split screen, system link, pieces handed to Halo 3's own holding (spawn
points, goal markers), the failure re-arm, a save while holding, soft-ceiling contact, stick layouts and
look inversion (standalone checks only), a real controller's analog sticks.

Void (hidden `--build` runs, Void_20261128_v3): `y2-void-snap`/`y3-void-installed` (Bridge, Medium: two copies snap
exactly 2.00 apart, installed game too), `m1-platform` (Platform, Large from the Teleporters menu: 4.00), `m6-window`
(Window from the Goals menu: 2.00), `m7-block` (Block 2x2 through VOID_NAMES: 2.00).

Diagnostic option `halo3mp_advanced_forge_test_offset=dx,dy,dz` (with
`halo3mp_advanced_forge_trace`) places a grabbed piece beside the last dropped one;
an optional fourth value turns it by that many degrees.
