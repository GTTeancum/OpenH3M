# Sword Base (Reach 20_sword_slayer -> Halo 3 360) - study notes

Built with ho2h3 from the ElDewrito Reach Advanced Multiplayer package (cfg `tools\reach360-port\maps\swordbase.cfg`,
Isolation basis). Converter README: `tools\ho2h3\README.md`. Working folder: `C:\Programming\GitHub\OpenH3M\.local\swordbase`.

## Installed (staged 2026-12-11): SwordBase_20261210_v1

`C:\X360\OpenH3M\content\0000000000000000\4D5307E6\00000002\SwordBase_20261210_v1`, map ID 1757, content ID 0C8E94AC78C0A3DE89A245240078E9DF7E408C09, replacing SwordBase_20261201_v3 (deleted at once). Rebuilt and staged 2026-12-11 (user 2026-12-10 "Yes, rebuild them", after Installation 08's piece fixes): the same build with the four general ho2h3 fixes of 2026-12-05/10 (tools\ho2h3\README.md: ambient PRT packing, exact +1 vector components, DXT1 bump maps re-encoded as DXN by bump slot, Reach self-illumination); 75 bump textures re-encoded. The fixes were patched into the private converter copy `.local\swordbase\ho2h3-src` (originals kept in its `pre-20261210` folder) and rebuilt to `ho2h3-bin`. Checked on the PC port against the previous installed copy from three fixed camera spots (`C:\Programming\GitHub\OpenH3M\.local\rebuild-20261210\sb-sbs.png`, left old, right new): loads, same views, no fault seen; surface relief shows slightly more. No walk tests rerun and not tested on the Xbox 360 (user 2026-12-11: "I'd say we're good. No further runs needed").

## Previous (staged 2026-12-01): SwordBase_20261201_v3, Bungie's Covenant lift

`C:\X360\OpenH3M\content\0000000000000000\4D5307E6\00000002\SwordBase_20261201_v3`, map ID 1757, content ID
DD6556EF9C573AE9362A315FC1528E69A5C874A5 (SHA-256 of the file 352B194BE66E4ECBFD4501A6EEAA373F45F3CA411C9C50473CC5CC6F3F0C18AD).
Copied in byte-identical; `SwordBase_20261130_v7` deleted at once, repo candidate removed.

User 2026-12-01 (after v7 was staged, with an MCC reference shot of the atrium lift): the Covenant lift "should have a
covenant-like structure around it ... Please include it and repackage". v7 had only the stock Halo 3 lift device there.
- Bungie's crate sword_cov_grav_lift is in the Halo Online package (render/collision/physics models, metal and shell
  shaders, bitmaps, effect fx\gravlift). Halo 3 has no equivalent structure, so it is converted (cfg `convert bloc:...`)
  and placed at Bungie's position (cfg `place bloc:...`). Its own phantom carries Reach's values (direction 21 / 19,
  axis 4 / 3, marker "up", flags 0x8900 = ignores equipment, scenery, crates - same bit meanings in Reach and Halo 3).
  build.sh no longer writes Reach values into the stock permanent grav lift, so Forge's grav lift is stock again.
- Effect: its light volume had the same untextured "circular" albedo as the green lift (build.sh: same stock glow
  texture); the white stacked squares were the plasma particle fx\particles\plasma\plasma_soft_vertical
  (palettized_2d_plasma, fell back to diffuse_only): cfg `template ... _3_8_0_0_0_1_1_0_0_0`, as the green lift's
  sprites. Brightness ratio 0.5 / 0.125 variants changed nothing visible (not kept).
- Candidates (PC port): v1 structure in, white column; v2 + light volume texture, still white squares; v3 + plasma
  template: blue plasma column inside the purple Covenant housing, matching the MCC shot (`runs\c3_look\shot_126000ms.png`).
  The housing reads darker than MCC's (its metal shaders lose Reach's dynamic environment map on the closest template).
- Traversal v3: running onto it from 1.5 units: up to 29.96, bobbing; steering south lands on the walkway (-124.05,
  35.78, 29.21); v2 (same lift): east to the glass ramp (-117.86, 40.04, 25.58), north to a ledge (-124.31, 42.62, 26.56)
  - the stand-in reached the upper floor (30.5) once; steering timing varies. Wall base, green lift glow unchanged.

### Previously installed: SwordBase_20261130_v7 (staged 2026-12-01 morning)

Content ID 4E24D39B37B604FB334A3263C06BF9ACE66476C3 (SHA-256 ABC8A2842883D630D19BF33AE8AEEB59DBB1D3585B42D0C0D8C46C01BB063DE2),
the glass and lift build (section "User play test of the staged v3" below); replaced `SwordBase_20261130_v3` (content ID
DB67230B2454EC695C8FD2438A4BA448008F6DE5). In-place tests (`runs\s7_*`): wall base, stairs 28.35 -> 29.93, lift bobbing.

### Previously installed: SwordBase_20261130_v3 (staged 2026-11-30)

DB67230B2454EC695C8FD2438A4BA448008F6DE5 (SHA-256 of the file ABBB8FCC0526FFC97F7E5699DEA2E0536C8CFFF604103A8B96911A54B4BF7778).
Built by `tools\swordbase-port\build.sh` (rebuild section below). Copied in byte-identical; the previous package
`SwordBase_20261126_v3` (content ID DBC248BF29BA04D049EB7A414A251B58263E3E22, the 2026-11-24 conversion compacted 2026-11-26)
deleted at once and the repo candidate removed (one LIVE copy per map).

Tests of the installed copy in place (`walk_test.py installed`, i.e. run_pc_port.py `--installed C:/X360/OpenH3M
--skip-install`; runs `.local\swordbase\runs\st_*`, every run loaded the staged file and map ID 1757):
- wall base, marks 1-5: walks from x -125.2 to -129.5 at body 22.24-22.28 (no bump), stopped by the real wall (picture);
- glass ramp, mark 7: 40.9 -> 36.4 rising 28.35 -> 28.78, no stall;
- 8-step stairs: 28.35 -> 29.93 in one walk;
- glass atrium drop: lands at body 24.86 and holds;
- lift glow, mark 6: soft green column with a yellow-green tint, no square cards, nothing blown out (picture
  `st_glow\shot_126000ms.png`).
Not checked: the game's map list thumbnail by eye, an Xbox 360, Reach water (still the stock puddle substitute).
The converted map (`.local\swordbase\swap\swordbase.map`) is kept so a different lift light strength can be built in minutes
if the user's judgement against Reach calls for it.

## Candidate, not staged: SwordBase_20261130_v1 (thumbnail only)

User 2026-11-30: "it needs the correct thumbnail from reach. Set it up but do not stage yet."
- `.local\swordbase\candidate\SwordBase_20261130_v1`, content ID F7D025D445299C8333793EFC029999F771A34CD9.
- Built by `.local\swordbase\repack_preview.sh`: the installed package unpacked (`unpack_live.py`, read-only), the five
  previews rebuilt from Bungie's Sword Base picture, repackaged; STFS hash tree verified; map and map info byte-identical
  to the installed package (`candidate_verify.json` vs `installed_v3_verify.json`).
- Picture: Reach 360 `C:\X360\ISOs\Halo Reach\maps\images\m_10_sword_slayer.blf` (Reach's own
  `maps\info\20_sword_slayer.mapinfo` names image `m_10_sword_slayer`), JPEG cut at SOI/EOI ->
  `.local\swordbase\preview\m_10_sword_slayer.jpg` (400x160; the same cut reproduces Reflection's m_52_ivory_tower.jpg
  byte for byte). Was: an in-game capture with the weapon in view.
- Not yet looked at in the game's map list.

## User play test 2026-11-30: marks (`.local\swordbase\marks_20261130_run1.txt`)

Collision ("something invisible in the way"), marks 1-5 and 7-9: every one sits on or against a wedge from the
converter's stair-ramp generator (`tools\ho2h3\Ramps.cs`; 228 wedges in BSP 20_sword_slayer, held by collision-only
instance 17 `ceiling_edger_12`). Found with `ho2h3 raycol` / `sphere360` on the installed collision and the ramp list
from a scratch reconversion with `HO2H3_RAMP_POINTS` (`.local\swordbase\rampscan\ramp_points.txt`; same 228 wedges).
- Marks 1-5 (-126.0, 42.2, floor 21.9): one wedge, "step" 21.90 -> 22.40, at Reach's collision-only wall base in the
  atrium (`collision_collision_only_wallbase`). Feet at marks 4/5 rest on it at 22.34.
- Marks 7-9 (-134.5, 40.0, z 28.0): four wedges, "steps" 28.07 -> 28.27 / 28.47, on the edges of the glass atrium ramp
  (`poop_oni_atrium_ramp_c`, glass panels), which Reach already covers with its own sphere-only ramp
  (`collision_ramps_sphere_only_001`). Feet at mark 9 rest on one at 28.31.
- Also seen: four wedges ring the base of the upper gravity lift (-136.5, 47.5, 23.5 -> 24.0).
The generator treats every 0.08-0.5 tall vertical face with floor in front and a walkable top behind as a stair step,
so wall bases, panel edges and pads get invisible slopes.

Effect ("square cards"), mark 6 (-135.5, 49.3, 23.5, facing the upper lift at -136.9, 47.5): the lift's
`gravlift_oni_plasma` effect. Its plasma particles (`plasma_green_vertical`, `plasma_arcs`) use Reach's particle albedo
`palettized_2d_plasma` (base map, second map, palette, alpha map); ho2h3 found no Halo 3 option and fell back to
`diffuse_only` with the base map only (a tiling cloud texture), dropping the alpha map that gives each sprite its round
edge -> square cards. The same effect's light volume (Reach albedo `circular`, procedural round falloff) and beam
(`palettized_2d_plasma`) fell back the same way.

## Rebuild 2026-11-30: Bungie's collision, lift glow, Forge order (user: "Bungie's own collision"; "fix the other issues")

Pipeline and commands: `tools\swordbase-port\README.md`. Candidate `.local\swordbase\candidate\SwordBase_20261130_v2`
(content ID 46E6C428CCCF1B49324468D0BD88A7DB64B6041D), not staged.
- Collision: H3EK `tool structure` on Bungie's 20_sword_slayer (HREK, Foundry -> General-101 ASS): 3,974/32,767 surfaces,
  normal format. CollSwap: structure 3,427 -> 3,974 surfaces, 438 piece definitions take the kit collision, 1 kept as
  converted; no generated ramps in the main BSP; leaf -> cluster check 0 of 716,441 points differ; portal planes 32 found,
  1 added. The shared BSP (exterior shell) keeps the converted collision and 13 generated ramps, all at z 1-11 outside
  the base (`.local\swordbase\rampscan2\ramp_points.txt`), 10-20 units below the playable floors: unreachable.
- PC port walk tests (`walk_test.py`, installed Spartan.exe on run-folder data, nothing staged; body height logged):
  - wall base, marks 1-5, start (-125.2, 42.18) facing 167 deg: old v3 stops at x -125.63 (body 22.26); v2 walks on to
    x -129.5 at body 22.24-22.28, no bump;
  - glass ramp, marks 7/8, facing -y: v2 walks 40.9 -> 37.3 and 40.8 -> 36.95 rising smoothly 28.35 -> 28.7, no stall at
    y 39.8 where the wedges were;
  - the only real flight among the old ramp spots (8 steps, 28.07 -> 29.65, (-123.8, 44.3) -> (-121.3, 44.8)): v2 climbs
    28.35 -> 29.93 in one walk;
  - glass atrium ramp drop (-116.687, 36.371 from 27): lands at body 24.86 (surface 24.49), holds.
- Forge item table sorted after compaction; physics blocks 0 of 352 misaligned (phmoalign on a copy).
- Lift glow: plasma sprites on stock palettized_plus_billboard_alpha (Reach's palette soft_plasma_green and alpha map
  fire_large kept), beam on palettized_plus_alpha (alpha contrails\beam), light volume texture
  fx\lens_flares\_bitmaps\light_volume_glow (stock Halo 3 gravity lift's "outer_glow" uses it). Pictures at mark 6
  (`.local\swordbase\glow_variants.png`): the square slices are gone, but the column stays blown out yellow-white. Variants
  without the lift's dynamic light and without the plasma effect show the light is the cause: without it, the plasma
  effect is a soft green column with sparkles. The light (`ligh ...\gravlift_oni_plasma`, attached to effect scenery
  gravlift_oni_light) is Reach's yellow (245, 255, 45) with an intensity range 0 -> 8 flickering at 10 (function data);
  stock Halo 3's own gravity lift light (`objects\equipment\gravlift\fx\gravlift_on`) uses 0.15 -> 0.5. Variants at 1/4,
  1/8 and 1/16 of Reach's range (`post_variant.sh` with `patch_bytes.py`; ReachPort set cannot write function data).
  Pictures (`.local\swordbase\glow_light_strengths.png`): 1/4 still washes the column and pillars out; 1/8 shows the
  green plasma column with a yellow-green tint on the surroundings and nothing blown out; 1/16 a little dimmer. 1/8 chosen
  (peak 1.0, near stock Halo 3's lift light) and written into build.sh; to be judged by the user against Reach.
- Forge (candidate, `run_candidate.py --forge`, D-pad up, X, A, A): palette opens, an assault rifle is placed (budget
  $1,768 -> $1,766), no fault to the end of the run (`.local\swordbase\forge_test.png`).

**Candidate `.local\swordbase\candidate\SwordBase_20261130_v3`** (content ID DB67230B2454EC695C8FD2438A4BA448008F6DE5;
STFS hash tree verified): v2's conversion with the lift light at 1/8 (`post_variant.sh` = build.sh's steps; build.sh now
includes the patch). Same collision as v2, so v2's walk tests apply; glow and Forge tested on this package. Staged
2026-11-30 (Installed section above); v1 and v2 candidates were deleted when superseded.

## User play test of the staged v3, 2026-11-30 evening: glass and gravity lift

User: "Collision looks good, but the glass is incorrect everywhere. Please check against the original"; "The gravity lift
is also missing". Candidate `.local\swordbase\candidate\SwordBase_20261130_v7` (content ID
4E24D39B37B604FB334A3263C06BF9ACE66476C3, STFS hash tree verified), not staged. Pipeline: `tools\swordbase-port\README.md`.

Glass. Bungie's Sword Base BSP uses three Reach glass shaders (rmgl, Halo 3 has no such group) - m20_glass_panel_no_break
(green atrium panels, window walls, atrium glass), m20_glass_panel_high_opacity (glass floors, porches, atrium ramps),
m20_interior_glass_panel (railings) - plus two ordinary glass shaders (m20_glass_panel_no_break, the skylight's
m20_glass_panel_no_break_large). Locations from Bungie's scene: `.local\swordbase\glass\glass_spots.txt`.
- Was: the cfg mapped every rmgl to Avalanche's side_hall_glass03 (frosted, scuffed white base map, white tint, glass
  material, dynamic cube map): every pane drew milky white.
- Reach's own glass (HREK export-tag-to-xml, values from the package's compiled constants, Reach glass.fx /
  blend.fx): alpha blend; colour = base map x detail map x albedo colour (no_break 0.21/0.34/0.29, alpha x2; high opacity
  0.07/0.11/0.09; interior 0.21/0.34/0.29) lit, + two-lobe specular + per-pixel cube map m20_atrium_cubemap (contribution
  1, interior 4), opacity = albedo alpha raised toward glancing angles by an opacity fresnel (coefficient 1, steepness 3);
  no area specular. Bungie's atrium screenshot: clear cyan-tinted glass, sky seen through, dark frame bars.
- Now: each rmgl converted onto stock template _0_1_0_2_2_1_0_3_0_0 (albedo default, standard bump, specular mask texture
  = white, two-lobe phong, per-pixel cube map, alpha blend) with its own textures and values by name (converter change in
  the private copy, `HO2H3_GLASS_SHADER`); the bump takes the detail bump (frame bars) where Reach has a detail bump;
  area specular 0. Not reproducible on a stock template: the opacity fresnel (panes are a little less reflective and
  opaque at grazing angles than Reach's).
- Skylight panels (no_break_large, double multiply): the only stock double-multiply templates carry self-illumination;
  the closest one's intensity set to 0.
- Pictures (`.local\swordbase\glass_and_lifts_before_after.png`): window - milky haze gone, the room behind and Reach's
  thin bars visible; ramp - frosted white panels now Reach's dark high-opacity glass; ceiling - frame bars, no frost.

Gravity lifts.
- Atrium lift (crate sword_grav_lift_c, (-119.98, 30.55)) worked (floor 22.6 -> landing 28.86), but its vapor-shell
  column drew almost nothing: Reach's shader is self-illumination only (two_detail albedo, material none, illum_detail,
  alpha blend) and the closest match dropped the self-illumination. Now stock _0_0_0_0_0_0_5_3_0_0 (illum_detail, alpha
  blend; the static second vapor layer goes), albedo colour black alpha 1 (no lit diffuse, as Reach's material none).
  Picture from the landing: the shaft now shows the glowing vapor column.
- Covenant lift: Bungie's scenario places crate sword_cov_grav_lift ("lift_purple") at (-123.857, 39.962, 21.735); the
  Halo Online port's scenario and map variant leave it out (the package carries the tag). Stock asset policy: stock Halo 3
  permanent grav lift (Sandbox Forge's) placed there (cfg `place`). Stock values: the player bobs 23.2 -> 25.6, never
  reaching a floor. Reach gravity-lift exception (AGENTS.md 2026-10-28, `tools\warlock-conversion\REACH-CONVERSION-PROCESS.md`):
  - Fields: phantom type (physics model) - the same structure in Reach and Halo 3 (Hookes law, centre, axis, direction,
    alignment acceleration / max velocity); direction = along the phantom's marker (Reach "up", Halo 3 "direction_up",
    both +z in their models), axis = toward the marker's axis; units world units / s and world units / s^2.
  - Reach (Reach 360 map, ReachPort dump): direction 21 / 19, axis 4 / 3; phantom pill 0.51-1.11 above the base,
    radius 0.6. Halo 3 permanent lift: direction 16 / 4, axis 0.8 / 0.8; pill -0.03-1.27, radius 0.5 (kept).
  - Copied: direction 21 / 19, axis 4 / 3 (build.sh; ReachPort set needs "19.0": "19" was stored as integer bits).
  - Traversal (PC port): standing on it: launched to 28.9 and back, repeating; walking onto it: to 31.3; steering north
    lands on the upper floor (-123.6, 42.8, 30.5), south on the walkway (-124.0, 35.2, 28.9), east on the glass atrium
    ramp (-118.2, 40.1, 25.6), west falls back to the atrium floor.
  - Side effect: Sword Base's Forge palette (shared from Isolation, Sandbox Scenery) offers the same permanent grav lift, so
    Forge-placed grav lifts on this map get Reach's values too. To the user.
- Regression on v6/v7 (PC port): wall base, 8-step stairs, glass drop, both crate lifts, mark 6 glow unchanged.

## Fixes the 2026-11-24 build lacked (list of 2026-11-30 morning; all but water done in candidate v3 above)

- Forge item table order: the installed map's simulation definition table is unsorted (compaction renumbered tags after
  conversion), the Void Forge-crash fault; `fix_simulation_order.py` sorts it. A sorted copy was made 2026-11-27
  (`.local\void-check\SwordBase_20261126_v3\sword_base.map`) but never installed.
- Physics block alignment (2026-11-28): 4 of 310 rigid-body / material blocks misaligned (checked with `ReachPort
  phmoalign` on a throwaway copy); repair in place with phmoalign.
- Collision from the official tool (Reflection / Penance route, `tools\ho2h3\CollSwap.cs`): Bungie's Sword Base source is
  in the Reach Editing Kit archive (`Z:\SteamLibrary\steamapps\common\HREK\HREK.7z`: 20_sword_slayer scenario and its
  three structure BSPs), not yet extracted.
- Reach water (Penance's converter changes, `tools\penance-port\ho2h3-changes`, not merged into tools\ho2h3): Sword
  Base's fountain water is the stock Rat's Nest puddle substitute.
- Attribution: no Sword Base line in `tools\warlock-conversion\MAP-CREDITS.md` yet.
