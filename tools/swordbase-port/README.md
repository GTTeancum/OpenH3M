# Sword Base port (Reach 20_sword_slayer -> original Xbox 360 Halo 3)

User 2026-11-30: fix the invisible-collision spots with "Bungie's own collision", fix the lift glow's square cards ("it
just has to match color and intensity"; a Halo 3 effect may fake it), and the other open issues (Forge item table order,
physics alignment, credits, Reach's own thumbnail). Same route as Penance (`tools\penance-port`) and Reflection
(`tools\reflection-rebuild`): the ho2h3 conversion of the Halo Online package keeps the look; collision comes from the
official Halo 3 tool's build of Bungie's HREK source and is swapped in (ho2h3 CollSwap). Study and evidence:
`tools\map-review\swordbase-study.md`. Work folder: `C:\Programming\GitHub\OpenH3M\.local\swordbase`.

## Steps

1. HREK source: `tags\levels\multi\20_sword_slayer\` from `Z:\SteamLibrary\steamapps\common\HREK\HREK.7z` (archive read
   only; lightmap BSP data left out) into `.local\asset-kit-hrek`, plus four dependency rounds (`kit_deps.py`; sounds left
   out; `.local\swordbase\kit\extract_deps.sh`). The Foundry import needed no more than that; stopped early.
2. `python launch.py import_reach.py` - unchanged Foundry 1.9.19 imports the scenario (3 BSPs, 1,869 placed pieces, 33
   portals, 759k polygons) -> `.local\swordbase\swordbase-reach-source.blend` (`import-report.json`).
3. `python launch.py prepare_h3_scene.py -- 20_sword_slayer --drop-render-only` -> `swordbase_20_sword_slayer.ass`.
   Changes from Penance's script: Reach cookie cutters (13, AI pathfinding only) dropped with the seams; with
   `--drop-render-only` the 370 pieces Bungie flagged render-only are left out of the donor (no collision; H3EK tool
   asserted on one, connected_geometry_plane_builder.cpp #4092).
4. ASS into `.local\h3ek-source\data\levels\test\swordbase\structure\`; `kit_structure.py 20_sword_slayer <log>`; first
   run lists the missing Reach materials, `placeholder_shaders.py <log>` gives each a grey stand-in under its own name
   (92; donor only, never drawn in the game), second run builds: 3,974/32,767 surfaces, 1,509 planes, normal format.
5. `export_xml.py` (HREK tool) on the Reach scenario -> `reach_gameplay_to_h3.py <xml> levels\test\swordbase\swordbase.scenario
   levels\multi\riverworld\sky\riverworld.scenery` (72 starts, 131 respawns, a stock sky).
6. `kit_donor.sh swordbase` -> `.local\swordbase\kit-out\swordbase.map` (H3EK build-cache-file + 360 conversion).
   Collision material order: `export_xml.py` (H3EK tool) on the structure BSP, the "collision materials" block ->
   `.local\swordbase\kit_collision_materials_swordbase.txt` (71).
7. `build.sh <package name>` -> `.local\swordbase\candidate\<package name>`: private converter copy
   (`.local\swordbase\ho2h3-src`, built to `ho2h3-bin`: tools\ho2h3 plus Penance's portal-plane fix in CollSwap and
   several donors allowed, `;`-separated), map cfg `tools\reach360-port\maps\swordbase.cfg` (lift sprite and beam
   templates), the lift light at 1/8 of Reach's intensity range (`patch_bytes.py`) and the lift light volume's texture,
   compaction, Forge item table order, payload, Reach's preview picture, LIVE package. The converted map stays in
   `.local\swordbase\swap\` so `post_variant.sh` can make diagnostic variants from it in about two minutes.
8. Tests without staging: `run_candidate.py --candidate C:\X360\OpenH3M` (a copy of run_pc_port.py) runs the installed
   Spartan.exe in place - no new program path, so no Windows Firewall prompt - with game, user-data and cache folders
   pointed at the run folder, so the candidate is installed only there. `walk_test.py <package | installed> ...` uses it.

## Glass and lifts (2026-11-30, after the user's play test of the staged v3)

- Glass: the private converter converts Reach glass (rmgl, which Halo 3 lacks) onto one stock Halo 3 shader template
  with the glass's own textures, tint, specular and cube map (Convert.cs / Shaders.cs, `HO2H3_GLASS_SHADER`), written as
  rmsh `<name>_glass`; `HO2H3_PARAM_ALIAS` lets a template parameter take a source parameter of another name. build.sh
  reads both from the map cfg (`glass_shader`, `param_alias` lines; the shared build_map.sh ignores them). Before this,
  the cfg's `shadergroup rmgl` line gave every Reach glass Avalanche's frosted hall glass.
- `glass_spots.py` (Blender, via launch.py): where each glass material sits in Bungie's scene (largest faces, world
  centre and normal) -> `.local\swordbase\glass\glass_spots.txt`. Blender to game: game (x, y, z) = (-y, x, z) / 3.048.
- Atrium lift column (crate sword_grav_lift_c): forced onto a stock template that keeps Reach's self-illumination (cfg
  `template`, `albedo_scale` lines). Covenant lift Bungie places in the atrium (left out by the Halo Online port):
  Bungie's own crate sword_cov_grav_lift converted from the package and placed at Bungie's position (cfg `convert` and
  `place` lines; 2026-12-01, replacing a stock grav lift stand-in), its light volume given the stock glow texture
  (build.sh) and its plasma particle a stock palettized template (cfg `template`).

## Helpers

- `.local\swordbase\tagedit`: Sword Base's own TagEdit copy (write guard allows `levels\test\swordbase\`), so the shared
  copy in `.local\tombstone\tagedit` is not rebuilt while other sessions use it.
- `.local\swordbase\repack_preview.sh` / `unpack_live.py`: repackage an existing package with only the previews changed.
