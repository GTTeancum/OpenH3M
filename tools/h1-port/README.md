# Halo CE bundle prototype (h1bundle)

Three Halo 1 multiplayer maps (Boarding Action, Prisoner, Chiron; Chiron as TL-35 and TL-34 since 2026-12-22) as literal ports in one Halo 3 map, each its own
sealed level section, selected as saved Forge layouts. The base map (the map itself, no layout) is a 12-triangle box to
spawn in. User request 2026-12-18; package `HaloCEBundleTest_<date>_v<N>`.
Staged 2026-12-22 at the user's request ("Install now"): `HaloCEBundleTest_20261222_v8`, content ID
149BD6177022645872231AB90C5BC906089EE565, in the game's DLC folder; its four layouts (Chiron TL-34 usermap790B03EE8330FE0B0, Chiron
TL-35 usermap4F2CF835E855B2750, Boarding Action usermap7B919561F59FB3FD0, Prisoner usermapFA052A02418746E10) in
`C:\X360\OpenH3M\content\B13EBABEBABEBABE\4D5307E6\00000001\`. Testing stopped at the user's word: both Chirons and the starting box
seen in game; the teleporter runs, Boarding Action and Prisoner were not finished on v7.

Source: Bungie's compiled Halo 1 tags from the Halo CE Editing Kit (Steam HCEEK, read-only), unpacked to
`.local\h1ek-source`. Tags are read in plain Python through the General-101 toolset's tag reader (`h1tags.py`).

## Pipeline (run in this order)

| step | script | what |
|---|---|---|
| 1 | `h1_shader_plan.py` + `.local\h1port\tools\MaterialSwap.exe build-shader` | Halo 1 textures (artist colour plates) and Halo 3 shaders on disc option sets |
| 2 | `h1_sky.py`, then `sky_probe.py` | Halo 1 sky model -> JMS -> `tool render`; Boarding Action's space sky is the bundle's one sky; `sky_probe.py` replaces the placeholder default lightprobe `tool render` writes (re-run after every `tool render`) |
| 3 | `make_bundle.py` | base box + `h1_level.py` per map (render-only Halo 1 triangles, collision-only Halo 1 collision, bake lights) -> `tool structure` per section; refuses overlapping sections |
| 4 | `merge_light.py` | the five `*_light.npz` (Halo 1 lightmap triangles and pages) -> `.local\h1port\work\h1-lighting.npz` |
| 5 | `cfx.py 1.5`, `scenario.py` | scenario: sections, sky, base-box spawns, palettes |
| 6 | `bake_all.sh` | Halo 3 draft bake per section, base box last |
| 7 | `build.sh <package>` | kit cache (skip with `SKIP_KIT=1`), converter with Halo 1 lighting (`H1_GAIN`, default 3.0), Forge rows for CE Magnum and DMR, payload, previews, LIVE package |
| 8 | `make_layouts.py <packaged map> <out>` | the four layouts from Halo 1's own spawns, items, flags and teleporters |
| 9 | `test.sh <package> <run> <downs>` | PC port, hidden desktop, Forge; downs 0 base, 1 Boarding Action, 2 Chiron TL-34, 3 Chiron TL-35, 4 Prisoner |
| - | `thumbnail.py` | three shots in thirds split by 15 degree lines -> `.local\h1port\preview.png` |

## Findings (2026-12-18)

- Halo 1 levels hold no light a Halo 3 bake can use. With none, the bake shrank each section's lightmap to 4 x 4 pixels
  and the converter had nowhere to put Halo 1's lighting (level drew black). `h1_level.py` adds 16 bake-only omni lights
  at spread player starts; the colour and brightness shown are Halo 1's.
- A section's whole extent, sky shell included, must be clear of every other section: Prisoner inside Boarding Action's
  sky shell drew only the sky. Boarding Action's shell is far bigger than its visible ship (y -37 to 520).
- Brightness: gain 3.0 matches a Halo 1 reference screenshot of Chiron's teleporter hall (wall level 110 vs 104);
  Turf's 14.63 was about 5x too bright.
- Halo 1 Forge mapping: pistol -> CE Magnum; fuel rod (`plasma_cannon`) -> rocket launcher (Halo 3's fuel rod is not
  in multiplayer Forge); flamethrower -> DMR (user 2026-12-18, "Flamethrowers > DMR");
  health packs removed; race flags dropped; Boarding Action keeps 8 of its 10 ball spawns and 8 of its 9 hills (Forge maximum).

- Teleporters (user 2026-12-18: as the installed Chiron and Boarding Action conversions): their CE wall teleporter,
  `custom\objects\scen\mp_obj\hce_tele_flat_wide\hce_tele_2_way_flat_wide` from Halo Generational Combat (workshop
  2962955878, `maps\putput.map`, read only), ported by `build.sh` with Inject360 into a private copy of Headlong's
  basis, re-salted, and given the installed conversions' box trigger (`tele_box.py`); Forge row through
  `--forge-extra-teleporter` (`forge_world.py` accepts a scenery object). One per Halo 1 shield at its own place and
  angle; each pair of shields is one two-way channel (Chiron 15, Boarding Action 4). Trigger length per placement from
  the alcove's own walls plus 0.1 each side (`alcove_widths.py`, user: walking along an alcove's side must teleport):
  1.084 to 1.218; the object default (newly forged ones) 1.22. Boarding Action's lower shield at 1.85,241.56 has a wall
  on one side only (Halo 1's render and collision alike); its box takes the walled side's reach.
  Walk tests (`test.sh` with EXTRA_INPUT, TRACK_BOX): walking into Chiron's lower stacked shield comes out at its
  partner (104.2,3.3); Boarding Action's upper shield on one ship comes out at its partner on the other. Not walked:
  the other shields, edge approaches (user: trust the widening). The bundle's first hand-built teleporter (crate copy
  of the stock pad with Halo 1's shield model) did not teleport and is gone.
- Chiron's `car_greenlight` and Boarding Action's `greenlight` strip inside each teleporter alcove are left out (`h1_level.py` OMIT): Halo 1's screenshots
  show the alcove filled by the shield's energy, the Halo Generational Combat port has no such surface, and drawn it
  showed as a solid box (white, then green with Halo 1's tint; `h1_shader_plan.py` now carries transparent shaders'
  tint colour).
- Prisoner's wall "glyphs" (blocky dark patches): the Halo 3 bake's brightest value sets each section's lightmap
  storage scale, and Halo 1's lighting is stored under it. With the bake-only lights at strength 300 Prisoner's scale
  was 15,851, putting Halo 1's lighting at the bottom of the storage precision (median 2e-5 in steps of 1.5e-5).
  `h1_level.py` BAKE_POWER sets each section's light strength for a scale near 10. Also: the light carry now takes the
  Halo 1 triangle a point lies on (`h2_lightmap_port.py` sample), and the carried lighting is direction-free
  (`--h2-lightmap-flat`): Halo 1 lighting has no direction.

## Open

- Prisoner's own sky ported (`sky_prisoner`) but unused: as a second sky the kit cache held none of its texture data.
- Halo 1 decals; Halo 1 scenery left out by the user's no-H1-scenery decision.

## Fixes 2026-12-19 (user's walkthrough of HaloCEBundleTest_20261218_v2, marks 1-15)
- Glowing environment shaders (`h1_shader_plan.py` glow()): Halo 1 lights the base map with the illumination map's
  channels (red primary, green secondary, blue plasma, each times its on colour); the plan bakes base x that light into
  the self-illumination map. Chiron's fluorescent panels had shown the red mask as red light (marks 7, 10).
- Alpha test read from the shader_environment's own flags (`flags_1`), not the base shader's `flags`: ladders and
  Prisoner's floor indicator see-through again, Boarding Action's small light strips no longer cut out (marks 8, 13).
- Power-ups lifted 0.35 (their bounding offset) above Halo 1's floor point (`make_layouts.py`, mark 14).
- Boarding Action kill volume below 7 under its lowest deck (`scenario.py`; walk-off test: killed at -7.1, respawned)
  and an open-bottomed collision-only box around the play space (`h1_level.py` BOUNDS; marks 2-6). Unlike Halo 3's
  soft ceilings it also stops shots.
- Overlay stripes (marks 1, 9, 11, 12, 15): Halo 1 lays gratings, light panels, ladders, decals and the floor indicator
  1-6 cm in front of the surface behind; Halo 3 drew stripes of both. `h1_level.py` overlay_triangles() (overlaps.py
  pairs, gap 0.07) moves each front triangle and its back twin to a `<material>_ofs` copy with the kit's decal offset.
  Halo 1 triangles wind opposite to the kit's: the front one has the smaller n.A (the first try flagged the walls and
  covered Prisoner's lights). overlaps.py's box test now allows the gap along the normal.
- Teleporters "doing nothing": they sent the player, who came out facing into the destination's alcove, pressed against
  its back wall, in a room that looks like the one left. Halo 3 turns the player by the two ends' facings; every end now
  faces out of its alcove (alcove_widths.outward()). Walk tests: Chiron both ways, Boarding Action, Custom Games and Forge,
  and the installed copy.
- Walls darker for a second, then lighter: Last Resort's auto exposure. cfx.py writes h1bundle.camera_fx_settings
  (auto-adjust off, exposure 1.5); merge_light.py LEVEL_GAIN (Boarding Action 1.6, Prisoner 1.4, Chiron 0.6, linear; 0.3 left Chiron very dark, user 2026-12-19)
  keeps each map at the brightness it had settled at (screenshot means within about half a stop at five marks).

- Objective objects in every game type (user 2026-12-19: CTF flag stands in Slayer, Boarding Action and Prisoner):
  make_layouts.py gives CTF, oddball, hill objects and each game type's initial spawns their own game engine flag
  (ENGINE); checked in Custom Games Slayer: none of them placed. Thumbnail retaken from this build (Chiron's white lights).
- The "Halo CE Bundle" row at the top of the Select Map submenu cannot be removed by data (user 2026-12-19 asked; traced
  read-only in the decoded game image, no code changed). The submenu's list builder (0x82506060, reached through its
  vtable at 0x820575C8) looks up the map (0x821F7700), builds a default map variant from it (0x821F8F20, type 10) named
  from the map's own name, and adds it as row 0 (0x825057E8) with no other condition; only then do the saved layouts
  (0x825067D8: saved files of type 10 whose map ID matches) and other items (0x82506648) follow. The row count and row
  getters (0x82506638, 0x82506600) read every row from 0. If the map lookup fails there is no submenu at all. In game the
  row reads "HALO CE BUNDLE": the first 15 characters of the map's name "Halo CE Bundle Test" (the variant name field).

## Fixes 2026-12-19, second walkthrough (HaloCEBundleTest_20261219_v2; Prisoner marks 3 and 4 of that evening)
- Weapons stood on end (mark 4, all three layouts): make_layouts.py gives weapons (object type 2) a 90 degree roll
  (up = forward x world up) and lifts them WEAPON_LIFT 0.08 above Halo 1's floor point, as the Halo 2 ports do. Checked in
  game: Prisoner's assault rifle, sniper and plasma rifle lie on their sides.
- Player shadow thrown sideways onto walls (mark 3; user: Prisoner "should also have no shadows"): objects take their
  light from the sky render model's default lightprobe, and `tool render` leaves a placeholder lit from one horizontal
  side (+x +y). `sky_probe.py` writes an even fill (irradiance 1.0 every side, no direction). One sky, so all three maps.
  Checked in game at mark 3: no shadow on the wall.
- Coloured blotches in dark areas ("low resolution look in the shadows"): Halo 1's 5:6:5 lightmap pages give dark texels
  only a few levels per channel. With `--h2-lightmap-flat`, h2_lightmap_port.py now keeps each texel's brightness and
  takes its colour from a brightness-weighted Gaussian of its neighbourhood (CHROMA_SIGMA 3 atlas texels). Not yet seen
  in game at the user's spot (it had no mark).
- Ceiling lights still flickering ("The light texture should win"): Prisoner's blue lights and pin lights lean 2-3
  degrees off the ceiling behind them, so overlaps.py (parallel within 0.9999) never paired them. Pairs now: parallel
  within 0.998, every corner within the gap of the other's plane; h1_level.py picks the front one by the other's plane
  (an exact tie goes to the smaller triangle). Prisoner: all 128 light-panel triangles now lifted (blue 16 and pin 10
  added). Boarding Action and Chiron gain a few more front strips and trim. Not yet seen in game for each light.

## Fix 2026-12-21: Chiron TL-34 weapons black (HaloCEBundleTest_20261219_v3)
Objects take their light from the default lightprobe of the sky their cluster sees. The kit marks clusters of a section
without sky faces "visible sky -1" (scenario, zone set PVS): Chiron's nine and the base box, so objects there were unlit.
Stock maps mark every cluster of the main BSP visible sky 0. `sky_link.py` (run by build.sh on the converted map) does the
same; "attached sky" stays -1. Checked in game at three Chiron spots: the held rifle went from black to lit. The sky's
"active on BSPs" flags (0b110, without Chiron) were not changed and are not needed for this.

## 2026-12-22: Chiron TL-35 beside TL-34
User: TL-35 as the open version, "then we put in walls and teleporters to make it TL-34", walls not in the Forge menu; both
layouts published in the bundle. Source of TL-35: Halo 1 (MCC) map by Ludus, commissioned by Caleb, thanks to Navarone,
https://steamcommunity.com/sharedfiles/filedetails/?id=3052974050 (`chiron_connected.map`, read only; use approved, user
2026-12-22). No tags are published, so `h1cache.py` reads the compiled map in the shape `h1tags.py` gives.
- Each has its own section (user: "separate"): 3 `chiron` = TL-35 at (120,20,0), 4 `chiron34` = Bungie's TL-34 at (120,60,0), about
  10 MB more lightmap. v1-v6 of the day first made TL-34 from wall pieces on TL-35's level; dropped, because TL-35's hallways run
  through TL-34's teleporter alcoves (16 of 30 partly behind them) and the user found the result ugly.
- "Teleporter is blocked": the arriving player needs clear room; 0.21 between shield and wall worked, 0.12 did not. CLEAR 0.24.
- `PARALLEL=1` lets `test.sh` run beside other game copies, with its own save folder; no spawn-N.png then (shared names).
- `tele_test.py`: every shield as entrance and exit, 3 doors a run. A player must stand clear of all teleporters before the
  next one works, and a small TRACK_BOX keeps the log from overflowing.
- Light: TL-35's hallways are near black beside its rooms; `merge_light.py` LEVEL_POWER 0.55 lifts shadows, full light unchanged.
- Starting box: no bake light, so its lightmap is 4 x 4 pixels (about 10 MB of kit texture before); its even light comes from
  `base_light.npz`.
  The kit writes brightness scale 1e-4 for a section baked without light, which turned the box black; `h2_lightmap_port.py` and
  `lightmap_importer.py` now write a usable scale for such a section.
- `test.sh` picks the layout 1.8 s after the list opens (0.5 s was too soon and loaded the bare map).
- Black gaps between ladder rungs (user mark, TL-35): the cut-out works, but Halo 1 baked the panel behind each ladder black. `h1_level.py`
  behind_ladders() gives those surfaces the ladder's own light; `h2_lightmap_port.py` _override() applies it by exact test, all four maps. v8.
