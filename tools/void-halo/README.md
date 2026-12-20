# Installation 08

Void (the ho2h3 conversion of ElDewrito's Forge canvas, `tools\reach360-port\maps\void.cfg`) renamed **Installation 08**
and given the sky and lighting of the warthog run at the end of Halo 3's last campaign level, The Halo (user 2026-12-04:
"Void will now be taking the lighting and skybox of the last Halo 3 campaign level" / "specifically the sky/lighting I want
is the warthog run at the end of the level"; Void only, Impacted keeps its space sky). Same internal name (`void`) and map
ID (1755) as Void, so Forge layouts saved on Void still attach; the menu name comes from
`tools\warlock-conversion\snapshot\tools\build_dlc_payload.py`.

## What the warthog run uses

From the H3EK source of `levels\solo\120_halo\120_halo` (the 360 campaign map is not on hand: multiplayer disc only, so
the editing kit's tags are the only source; noted against the stock-asset policy):
- sky: `levels\solo\120_halo\sky\sky_03\sky_03.scenery`, the only sky the warthog run's zone sets (100/110/120) attach
- camera effects: the scenario default `levels\solo\120_halo\sky\halo.camera_fx_settings` (the run's clusters use index 0
  with an empty BSP palette, so the darker/brighter palette entries are not used)
- atmosphere: `levels\solo\120_halo\sky\halo.sky_atm_parameters`; chocolate mountain `levels\solo\120_halo\halo.chocolate_mountain_new`

These replace Void's sky_void, its camera effects, 45_aftship atmosphere and riverworld chocolate mountain (four `object`
lines at the end of void.cfg). Void's floor lighting is Halo Online's own bake and is unchanged; objects (Forge pieces,
players, weapons) are lit by the new sky.

## Route

`build.sh <package name>`: donor level (donor.py, official tool) -> ho2h3 (donor.cfg) -> stock folder with the donor ->
Void's usual build. ho2h3 gained Halo 3 PC cache input for this (tools\ho2h3\README.md, "Halo 3 PC source caches"):
the earlier attempt through the warlock converter produced a donor with unnamed tags that ho2h3 could not copy.

Shaders: 23 of 28 sky shaders have an exact stock Halo 3 template; five use the closest one (the 360 multiplayer disc
lacks their option sets): three terrain arms (three-detail-blend albedo -> default), the sky dome (simple self-illumination
-> off) and the centre clouds (3-channel self-illumination -> from diffuse).

## Object lighting (checked 2026-12-05)

Objects take the warthog run's light. Void's level has no light probes of its own (no air probes, no scenery or machine
probes) and no floor in its structure, so objects fall back to the sky's own default light probe, and that probe is
sky_03's: all 48 coefficients in the built map match the H3EK source (dominant term 0.307/0.233/0.153, the warm orange of
the run). Checked from the built map's data, not from a picture (user: "No side by side tests. Yes or no?").

## Reflections (2026-12-05)

ho2h3 cfg keyword `bsp_cubemap <bitm:name>` (tools\ho2h3\README.md) sets every structure BSP's reflection map; void.cfg
now uses the warthog run's own, `levels\solo\120_halo\120_halo_120_bsp_100_cubemaps`, grafted from the donor in place of
Void's. No visible difference in the captures.

## Status (2026-12-10)

`Installation08_20261210_v1` staged in the game's DLC folder, replacing `Installation08_20261205_v8` (deleted). Content ID
194A090786349FD74583762A41BAB5A7336D257C. It finishes the Forge World pieces (user 2026-12-05: "All of the non-rock scenery
pieces look screwed up"; after v8: "One block from one angle is not proof", "see how broken that looks?"). Converter
fixes, all in tools\ho2h3\README.md: Reach's material models as Halo 3's Cook-Torrance (void.cfg `reach_material_model`;
they had fallen to matte), the panels' blue glow trims (Reach-only self-illumination options), and the cause of the hard
light/dark quarters and stripes on flat faces: the panels' bump maps were plain DXT1 colour, which Halo 3 reads as a
constant tilt that flips across mirrored texture halves; now re-encoded as DXN like stock bump maps (14 bitmaps). Also
fixed in passing: exact +1 normal/tangent components were stored as -1. Candidates v9-v13 (2026-12-05) were
tuning steps, never staged. Checks on the PC port, hidden desktop: Wall (Goals), Bridge Medium and Block (Scenery) and
the bunker placed in Forge on the candidate and circled from ten angles plus one from above; Wall and bunker repeated
on the installed copy. Faces are now even from every angle; remaining dark areas are angled faces turned from the
light (the block's sides have 96 angled triangles). Evidence: `.local\void-halo\evidence\pieces-before-after.png`
(left v13, right the staged build), `.local\void-halo\evidence\orbit-wall-20261210.png`, `orbit-bridge-20261210.png`,
`orbit-block-20261210.png`, `orbit-bunker-20261210.png` (same folder). Not tested on the Xbox 360.
v8: the pieces were nearly black with stray lit triangles; a converter fault in their per-vertex occlusion, present on
Void too (ho2h3 README, "Ambient PRT"): `.local\void-halo\evidence\block-v7-vs-v8.png`.
v7: the haze far below the glass floor is the warm red of the sky's haze instead
of pale blue-white (see "Deep haze colour" below; v4-v6 were tuning builds, never staged). v3: the sky's lit metal pieces
(big pipes, generators, underplating) get correct surface directions (ho2h3 Halo 3 PC vertex fix, tools\ho2h3\README.md);
v2 had added the reflection map above and the new menu picture. Checks on the PC port, hidden desktop: candidate and
installed copy load and are viewed from the grid's edge (three views, compared with v3). Evidence:
`.local\void-halo\evidence\void-vs-inst08.png` (left Void, right Installation 08),
`.local\void-halo\evidence\inst08-forge-and-installed.png`, `.local\void-halo\evidence\thumbnails-installed.png`
(map list from the installed copies of Installation 08, Impacted and Awash), `.local\void-halo\evidence\thumbnails-crops.png`,
`.local\void-halo\evidence\slabs-v2-vs-v3.png` (looking down through the grid, left v2, right v3),
`.local\void-halo\evidence\haze-v3-vs-v7.png` (three views from the grid's edge, left v3, right installed v7).

Menu picture (user 2026-12-05: "update the thumbnail ... ensure none of these maps have the grid in the thumbnail"): a
`--nohud` capture standing 0.5 units inside the grid's edge (the grid is ff_grid_object, +/-15 units at z 1.7) looking out
at the sky_03 spire, cropped to the top 530 rows: `.local\void-halo\preview.png`, camera points
`.local\void-halo\thumb-points.txt` (run_pc_port.py `--benchmark-points`, `--extra-args=--nohud=true`).

White area under the floor (looked into 2026-12-05, user "Yes, fix them"): not a conversion fault. It is the warthog
run's own fog. sky_03's lowest piece, sky_03_general_underneath (dark red), is a flat disc about 950 units below the
grid (z about -960, out to 7,000 units). halo.sky_atm_parameters' haze has its sea level at -120 and a Mie height scale of
2, so the fog becomes total far below the track and the disc draws as flat pale haze; the campaign's track and ground block most
views down (not compared against the campaign itself); here the glass floor shows it. Both the warthog run's BSPs (100/110/120) and Void's BSP have an empty atmosphere palette
(cluster index -1), so the same default fog applies. Test (throwaway build, every atmosphere entry's fog switched off):
the white is gone and the dark, textured underside shows, but the sky above loses its haze, so switching fog off is not a
fix (`.local\void-halo\evidence\slabs-v3-vs-fog-off.png`, left v3, right fog off). The menu picture is cropped to leave the area out.

Deep haze colour (user 2026-12-05, after the fog finding: "you're right about the haze. Let's just get that appropriately
colored"). User override of the stock-asset policy, scope: Installation 08's atmosphere colour only. The map uses its own
copy of halo.sky_atm_parameters (levels\test\voidhalo\halo_inst08, made by donor.py; the stock tag is unchanged) with
the fog colour of entries 0-4 set to a warm red (0.882, 0.219, 0.127) and their intensity x 0.27; density, heights,
sun direction and the already-red entries 5-6 are stock. The engine keeps the fog's brightness when its colour changes,
so colour sets the hue and intensity the brightness. Tuning builds, measured on screen from the grid's edge:
v4 (deep mist thinned, Mie height scale / 20) no visible change; v5 (colour only) a glowing peach, red clipped; v6
(intensity x 0.45) right in one view, too bright in the others; v7 matches the haze beside it (view 2: 172,80,60 against
159,79,60; stock 190,196,207). The sky above is unchanged (78,44,45 -> 81,46,47).

- Not tested on the Xbox 360.

## Status (2026-12-11)

`Installation08_20261211_v3` staged, replacing `Installation08_20261210_v1` (deleted). Content ID
B9FA49FAE362CA20A01C3AAD8C55E9DDCEE33C23. Adds Impacted's two asteroids to the Forge menu (one each, 2,000 apiece; their
fade distance fixed, tools\impact-port\README.md) and caps the menu's per-item limits at 255 (Reach Forge World's 300 had
become 44 in game; tools\ho2h3\README.md). Saved layouts Think Twice and Cyanic installed with it
(tools\warlock-conversion\FORGE-VARIANTS.md).

## Status (2026-12-12)

`Installation08_20261212_v1` staged, replacing `Installation08_20261211_v3` (deleted). Content ID
E96D7264523751A139E9AF4AB663F195A515CF54. User 2026-12-12: "Installation 08 will use terrain pieces from Awash": the
asteroids are off the menu, and Awash's ten terrain pieces (cliff, flat and hill in large/medium/small, grass plane) are on
the scenery menu, $10 and up to 8 each, named through void.cfg's new forge_name lines (donor.py lists them in the donor;
forge_stock copies them). Budget 10,000. Seen in game: the menu shows "Cliff, Large" etc.; a placed Hill, Large draws and
stays put. Think Twice (7,100 of 10,000) and Cyanic (7,468) reconverted with every piece and installed; the installed copy
in place lists both, and Cyanic loads into Forge (.local\forge-layouts\asteroid-fix\runs\inst-i8-sheet.png).

## Status (2026-12-18)

`Installation08_20261218_v1` staged, replacing `Installation08_20261212_v1` (deleted). Content ID
BF3A6F3EF4E62816A7F41FF8E58FF99957C09327. Fixes grenades, dropped items and spawned objects falling through every Forge
piece (user report 2026-12-17). Cause: the level's collision box (structure physics MOPP bounds) was all zeros, because
Void's canvas has only 4 empty collision surfaces. Halo 3's line test only checks crates and other objects for a line that
crosses some level box, so on Installation 08 nothing moving by line test ever touched a Forge piece; players, who collide
through physics, were unaffected. ho2h3 now sets the box to cover the level's whole world bounds (tools\ho2h3\README.md).
Seen in game on Think Twice: a grenade thrown at the outer wall stops at its face and drops beside it (before: straight
through). Evidence: .local\forge-physics-survey\runs (box1, cand1, inst1).
