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
   bus, 8 road cones, 2 vending machines, 2 air tanks, crush barrel, 2 facade signs (their glass dropped), 6 red + 6 blue
   bridge marker lights. About 2,200 triangles in all.
   Omitted: hanging beam and plate on the crane (30-40 units up, out of play), 3 flashing red aviation flares, 8 Halo 2
   flag bases (Halo 3's CTF objects carry their own), the vending machine's invalid-shader part.
4. Gameplay (`h2_gameplay_to_h3.py`, which now maps vehicles): 183 respawn points; 33 weapons, 33 grenade pickups,
   overshield and camo; Warthog, Gauss Warthog, 2 Ghosts, Banshee, 2 machine-gun turrets (Halo 2 AP turret); CTF,
   assault, oddball, 12 territories, 5 King of the Hill hills; the one-way teleporter as stock sender/receiver.
   Not ported: Halo 2's 4 sniper/rocket ammo packs (Halo 3 has none).
5. Scenario: multiplayer, stock Last Resort sky (`levels\multi\zanzibar\sky\sky.scenery`, already in the slot), kill
   volume `kill_shark` (the ocean; Halo 2's only active kill trigger; Halo 3 treats `kill_*` trigger volumes as kill
   volumes). Halo 2's `kill_bldg1-4` were not in its kill-trigger list and are not ported.
6. Lighting: draft bake (`bake.py --blob 333`), about 3 minutes.

## Open items
- Steam lifts (2): Halo 2 vent lifts (push up 6.3 units, then out). No stock Halo 3 lift fits; question to the user
  pending (port Halo 2's own lift as Tombstone was allowed, or use a stock lift). Not placed in v1.
