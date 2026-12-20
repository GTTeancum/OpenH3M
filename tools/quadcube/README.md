# Quad Cube Test: sealed maps in one void (prototype, 2026-12-18)

Question (user, 2026-12-18): can several small maps (Halo CE / Halo 2 maps, to get round the 25 add-on map limit) live in
one map file as sealed level sections floating in a void, each reached through its own Forge layout, without seeing,
drawing or lighting each other? Prototype brief: "Four basic cube maps, individual variants of a big overall container,
each with different colored lighting and a skybox texture on the top. Place them fairly close, and light each one a
different obvious color that could potentially leak into the next map so we can check."

## What it is

- One scenario, `levels\test\quadcube\quadcube`, with four level sections (BSPs), one cube each: 16 x 16 units inside,
  8 tall, in a 2 x 2 grid with 3 units of empty space between neighbouring walls. Walls and floor are Lockout's stock
  white metal; the top face is sky (Last Resort's sky, so its sun shines in).
- One omni light per cube, 5 units up: A red, B green, C blue, D yellow, strength 300, reach 25 units (past the
  neighbouring cube).
- Cube B's six faces are cut into 40 x 40 grids (22,400 triangles after the kit's import, same look) for the drawing test.
- One zone set holding all four sections; the 360 converter keeps all four loaded at once (`--always-loaded-bsps`, new,
  generalising Forge World's two-section code in forge_world.finalize_residency).
- Base map: spawns in cube A. Four Forge layouts (Cube A Red ... Cube D Yellow) each remove those and put 4 respawn
  points, 2 Slayer starting points and a packing crate in their own cube.
- Map ID 1765, "Quad Cube Test" (build_dlc_payload.py). Test candidate only, not staged in the game folder.

## Build

1. `make_level.py`: writes the four ASS files and imports them with `tool structure` (TagEdit copy with only
   `levels\test\quadcube\` writable, in .local\quadcube\tagedit).
2. `scenario.py`: multiplayer, sky, Last Resort's camera/atmosphere settings and Forge menus, zone set, spawns.
3. `bake_all.sh`: draft bake of each section, cube A last (each bake rewrites the scenario-wide object lighting samples;
   with A first, the converter refused the map: "Per-BSP probes contain lighting absent from root probes").
4. `build.sh <package name>`: kit build, 360 conversion, payload, previews, LIVE package in .local\quadcube.
5. `make_layouts.py <map from the package> <folder>`: the four layouts as folder saves; `test.sh` runs the installed
   Spartan.exe on a private user-data folder holding them.

## Findings (PC port, QuadCube_20261218_v4/v5)

- Loads: the map lists as Quad Cube Test with its four layouts and starts in Forge; the sky shows through each cube's top.
- No light leak: each cube shows only its own colour, including the walls that back onto a neighbour
  (.local\quadcube\evidence\views-sheet.png). Expected: each section is baked on its own, with only its own lights.
- Each section draws only itself: standing in cube A, facing cube B or facing away, the game drew 286 draws and about
  39,470 triangles per frame, the same as before cube B was made heavy; standing in cube B, 70,750
  (.local\quadcube\evidence\draws2-sheet.png; old SDK build's `--d3d12_log_frame_workload`).
- Light strength: Bungie's usual 10 (Guardian, Last Resort) showed nothing with the light 5 to 8 units from every
  surface; 100 was clear in shade, 1,000 flooded the room. The bake quality (draft, direct only, low) made no difference.
- The void is unsafe: putting the player between cubes (a test-harness teleport) once moved them back into cube A; the
  second time the player died, and placing the respawned player there crashed the game (guest read of address 0). A real
  megamap must make sure no player or object can ever get outside its section: sealed walls and an invisible top.
- Layouts: each of the four lists under Quad Cube Test, names its own cube in the Forge lobby and starts the player in
  that cube (.local\quadcube\evidence\layouts-sheet.png). The base map starts in cube A.
