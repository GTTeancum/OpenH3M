# Reach Forge layouts

User decisions, 2026-10-23: port all five original layouts as selectable saved
Forge layouts sharing the existing map caches. Do not create five duplicate
maps. Preserve Reach Forerunner pieces on both halves; use stock Halo 3 gameplay
assets. The western half's display name is **Forge Cove**.

| Original layout | Base map | Source placements |
| --- | --- | ---: |
| Hemorrhage | Forge Gulch | 473 |
| Asylum | Forge Cove | 458 |
| Pinnacle | Forge Cove | 378 |
| Paradiso | Forge Cove | 629 |
| The Cage | Forge Cove | 414 |

These counts include Reach game-mode markers and equipment; they are not final
Halo 3 object counts. Paradiso's only placement across the approved divider is
a jetpack pickup. Its structural layout belongs in Cove.

## Source and verified readers

Original read-only source:
`D:\SteamLibrary\steamapps\common\Halo The Master Chief Collection\haloreach`.
Use `maps/forge_halo.map` and the five `map_variants/hr_forgeWorld_*.mvar` files.
The supported cache build is `Jun 21 2023 15:35:31`, version 13.

`snapshot/tools/reach_forge_variant.py` decodes the version-31 Reach layouts.
All five object counts, slots, palette indices and labels agreed with an
independent decoder. The Cage's position comparison differs by less than
0.001 source units because of float rounding over its large world bounds.
`reach_forge_palette.py` resolves the original 145-entry palette and cache tag
addresses. `StringTable` now accepts its section-relative debug addresses.

`reach_resource.py` reads the shipped cache's `play` resource table (segments
at +60), verifies page size/CRC, and converts rigid/ambient-PRT buffers to
retail. Reach index descriptors have an extra word before their byte count.
All 60 render models absent from the H3 workshop source passed resource
conversion: 3,671,374 bytes of uncompressed native geometry. This inventory
includes utilities that will instead bind to stock H3 assets.

`reach-collision-bridge` uses the existing installed TagTool DLL read-only to
expand Reach collision supernodes. `reach_collision.py` writes the expanded
geometry into retail metadata. All 60 collision models serialized with valid
node/plane bounds, totaling 403,360 bytes including alignment.

`reach_physics.py` explicitly translates the 51 missing fixed architectural
physics models. These pass structural conversion. Reach Havok shape type IDs
differ from H3; Reach MCC MOPP headers are 80 bytes rather than H3's 48.
Reach material IDs must be resolved through native global material names.
The generic installed TagTool reader is **not** reliable for Reach object roots
or polyhedron physics layout and must not be used to copy those fields.

Research: Assembly ReachMCC/Halo3 schemas, TagTool collision/physics conversion
sources, Reclaimer MCC headers, HaloMapStudio and BlamNetwork variant formats.
Private source extracts and audit reports remain under
`work/forge-world/variants/`; no extracted assets belong in Git.

## Shared-map candidates and saved-layout format (2026-10-23)

`stage_forge_layout_assets.py` now adds the required architecture, collision,
physics, materials, attached lights and palette entries once per shared map.
Existing palette indices remain stable. The candidates are
`work/forge-world/variants/rigid-fixed/forge_gulch.map` (182,124,544 bytes) and
`forge_island.map` (147,722,240 bytes). Their palette/hash manifests are
`gulch-assets.json` and `cove-assets.json` in the same directory.

`convert_reach_layout.py` writes original H3 uncompressed `mapv` version 12.1
with a 0xE090 native variant, salted tag-datum quotas and unchanged authored
placement vectors. Both candidates retain Sandbox's original RSA identity;
the converter verifies those signature bytes before using its signature hash.
It refuses a different base-map hash or an exceeded native quota/budget.

| Layout | Native placements | Spent / stock Forge budget |
|---|---:|---:|
| Hemorrhage | 254 | 582 / 1500 |
| Asylum | 390 | 975 / 1500 |
| Pinnacle | 301 | 573 / 1500 |
| Paradiso | 390 | 991 / 1500 |
| The Cage | 383 | 851 / 1500 |

Each native BLF is 57,837 bytes. Source-slot coverage and every exclusion are
recorded in `work/forge-world/variants/layouts/*.json`. Structural pieces are
retained. Redundant spawn points are thinned across teams/modes and space to
retain original H3 palette limits. Reach-only armor abilities, health packs,
unsupported mode markers, cinematic markers and scripted safe/kill volumes
are omitted; existing shared-world boundaries remain. Infection havens have
no native H3 counterpart. This is not an exact port of Reach-only modes.
Weapons, vehicles, lifts and teleporters use stock H3 behavior. Reach's Falcon
becomes a Hornet, its Revenant a Prowler and DMR a Battle Rifle.

**Mythic saved-file type is 10.** The external Blam-Network 12070 constant list
duplicates CTF/Slayer and labels usermap as 9. The original Mythic validator at
0x821F9558 classifies 1..9 as game variants and 10 as a map variant. Native
capture `20261023-030317-31588/proof-loaded.png` verifies Asylum appears beneath
Forge Cove after using type 10; type 9 was enumerated but omitted by the game.
Do not revert this field based solely on that external constant list.

`build_saved_layouts.py --layout LAYOUT.bin [--layout ...] --profile-id HEX16
--output NEW_DIRECTORY` packages each file as `sandbox.map` in an unsigned CON
saved-game container. Each package is 114,688 bytes. Profile ID must be the
destination profile, not an invented console identity. The current test set
uses the SDK's offline profile B13EBABEBABEBABE and lives in
`work/forge-world/variants/saved-content`. All five passed the actual runtime
STFS reader with every payload byte compared. This is not a signature or
console acceptance test. The LIVE map bundle remains separate.

The isolated native harness accepts `--saved-layout LAYOUT.bin` with a DLC
map. It copies only that save into its private profile, uses the original
`usermap%016lX%lX`/`sandbox.map` naming and selects the second map-list row.
`--layout-menu-check` stops at the saved-layout list. Forge Cove sorts before
Forge Gulch: from Last Resort, Cove is eight UP and Gulch seven UP when both
are present. Input remains entirely process-local; captures are native.
`--layout-overview-check` selects Forge, becomes the monitor, rises and turns
for architectural inspection; use at least 165 seconds and native captures at
130000, 145000 and 155000 ms. `--saved-layout-library layouts/` together with
`--layout-menu-check` checks all saves in the base map's list. Ordinary saved
layout walk checks preserve the authored facing instead of turning into a wall.

### Rigid geometry correction and native evidence

The first Asylum gameplay capture (`20261023-030534-35576`, 125000 ms)
exposed distorted newly converted geometry. Reach MCC's 36-byte rigid vertex
is **float4 position + ushort2 UV + short4 normal + short4 tangent**;
H3 MCC's 36-byte rigid record has a different layout. Matching stride is not
format compatibility. `reach_resource.py` now quantizes normalized positions,
preserves UVs, packs the native basis and reconstructs the missing binormal
using Reach position.W's handedness. Reclaimer's
`MccHaloReachVertexBuffer.xml` and TagTool's `VertexStreamReach.cs` document
these differences. The earlier structural resource audit did not detect this
semantic mismatch and is not a visual acceptance result.

All 114,549 rigid vertices across 52 source models passed an independent
position comparison within half a native UNORM16 step (maximum normalized
error 0.000007629511). `rigid-position-audit.json` records it. Corrected Asylum
run `20261023-031954-40076` selected the saved layout, loaded its shared Cove
base and rendered solid authored platforms/walls/arches at 125000 ms. Native
load checks passed. This is a visual/load check, not exhaustive game-mode testing.

`install_saved_layouts.py --manifest saved-content/manifest.json --content-root
REPOSITORY_LOCAL_CONTENT_ROOT` verifies packages, profiles and required base-map
hashes, then copies the small mutable saves into the existing content tree.
It refuses to overwrite changed saves. The SDK's existing discovery handles
them without any engine patch; do not send CON saves to its LIVE-only installer.

## Deployment and bounded native checks — 2026-10-23

Installed all five saves under the existing offline profile in
`work/dlc/installed-current/B13EBABEBABEBABE/4D5307E6/00000001`.
Select the base map, then the named saved layout in its list. Hemorrhage belongs
to Forge Gulch; the other four belong to Forge Cove. These are also available
in Forge, not five new entries in the main map list.

The updated LIVE bundle is
`work/forge-world/variants/live-bundle/9E5664F584C3EF95EF79084B2DD1ED49B76806A6`
(797,184,000 bytes; SHA256
`fc4282fcb0b60f436c0289335fc39ac1c4dc22e4a1a3d9912441efa57611a653`).
All 35 files passed the runtime STFS reader's full byte comparison. The Cage
test used the runtime's actual LIVE installer. `promote_layout_bundle.py`
verified the extracted files against the payload and manifest before promotion
into `work/dlc/installed-current`. Unchanged assets are hardlinked, and existing
profiles, disc maps, executable and bootstrap were preserved. The previous
content folder/header are retained at `variants/previous-installed-content`.
`variants/deployment.json` records the active content ID and file hashes.

Native evidence is under `.local/loading-traces/`:

| Layout | Run | Inspected result |
|---|---|---|
| Asylum | 20261023-031954-40076 | Solid authored walls, arches and platforms after rigid-stream fix |
| Pinnacle | 20261023-032703-44576 | Loaded tower and surrounding terrain; short walking check, close view |
| The Cage | 20261023-033502-31740 | Authored platform/wall assembly; short movement stopped against wall |
| Hemorrhage | 20261023-034536-572 | Forge monitor view shows base and vehicles in Gulch; 918 budget remaining |
| Paradiso | 20261023-034855-9688 | Forge monitor view shows island base and vehicles; 509 budget remaining |

Final installed-bundle menu check `20261023-035221-2596/proof-loaded.png`
shows Asylum, Paradiso, Pinnacle and The Cage together beneath Forge Cove,
with the existing map preview intact. Hemorrhage was selected and loaded
separately beneath Forge Gulch. The 33 changed/new Python files parsed without
creating bytecode caches; `git diff --check` passed.

These are bounded selection/load/visual checks, not exhaustive multiplayer,
objective-mode, audio, vehicle or collision tests. Native header/resource checks
also passed. Earlier Hemorrhage/Paradiso captures faced a cliff or sea and were
not counted as evidence of authored structures. No Xbox 360 hardware, system
link or complete 512 MiB memory-budget certification was performed.

The CON packages are prepared for the SDK offline profile. For an RGH console,
repackage using its destination profile ID; console acceptance remains untested.
The five packages total 560 KiB and do not contain duplicated map textures.

Cleanup removed the verified duplicate Gulch cache. Automatic approval review
blocked recursive removal of completed-test staging and `installed-candidate`
without a more specific reason. These remain; exact status is recorded in
`variants/cleanup-status.json`. Keep source inputs, current outputs, native
captures/logs and the explicit previous-content rollback.

## Chateau on Forge Gulch, Think Twice and Cyanic on Installation 08 — 2026-12-11

User 2026-12-11: Chateau (Reach Forge World layout) goes on Forge Gulch; Think Twice and Cyanic on Installation 08
instead of Forge World; each behaves like a stock Halo 3 saved layout (listed under its map, playable, editable,
re-saveable), stock Halo 3 gameplay items, within Halo 3 limits. Credits: MAP-CREDITS.md.

### Fitting Chateau's pieces into Forge Gulch
Chateau uses 12 Forge World pieces the Gulch menu did not hold. Forge Gulch was first slimmed (ForgeGulch_20261211_v1,
DLC-INSTALL.md), leaving 1.9 MB under the console's 157,286,400-byte map limit; the first staging run was 169 MB.
`stage_forge_layout_assets.py --reuse-pages --reserve 0xA0000` now brings it to 157,208,576 bytes (78 KB spare) with:
- identical resource pages stored once (`CacheRegistry.reuse_identical_pages`): 10.9 MB of the pieces' textures and
  geometry already exist in the map byte for byte;
- the old copies of the six tables `CacheRegistry.finalize()` rewrites (resources, pages, streaming, locations,
  control data, tag index; 1.5 MB) handed back to new metadata (`CacheRegistry.recycle_old_tables`,
  `MapBuilder.recycle`, best fit, adjacent regions merged) instead of growing the metadata reserve;
- imported grayscale linear textures stored as A8Y8 exactly as `narrow_gray_textures.py` stored the map's own
  (`narrow_new_resource`, lossless round trip checked), so they match the narrowed pages and are stored once.
The layout: `convert_reach_layout.py ... --name Chateau --home 'Forge Gulch' --signature-hash 0x59a2a65c`, no offset
(Chateau stands in the canyon near Gulch's spawn, as Hemorrhage): 349 placements, 1,038 of 1,500 budget; left out:
Reach-only mode labels, scripted kill/safe volumes, cinematic cameras, six health stations (2026-11-22 rule) and nine
Reach crates/cones that are not in Gulch's Forge menu. map_palette.py cannot name the 12 new menu entries (their
labels are display names), so their names were filled from the staging report.
Check (PC port, candidate package, private user-data folder with the saves): the Forge map list shows Forge Gulch,
Chateau and Hemorrhage under Forge Gulch; Chateau loads into Forge, edit mode works, budget 462 left
(`.local\forge-layouts\gulch-work\run-chateau`).

Falling pieces (user 2026-12-11: "Chateu is utterly broken"; the evidence screenshots of that check already showed
leaning and toppled slabs). Not the source or the conversion: the user's 360 save of Chateau
(forgeworld_chateau_default.bin) decodes to the same 425 placements as the MCC file, piece for piece, and the pose
decoder matches HaloMapStudio's published reader. The cause is Forge Gulch's own pieces: in Ryno's MCC port every
Forge World piece's physics body is fixed except ff_walkway_small_cover and ff_arena_window, whose rigid bodies are
free-moving boxes (motion type 2), so they fall when the layout loads. Chateau uses 40 and 4 of them; Hemorrhage none
(why it looked right). `fix_piece_physics.py` sets those two pieces' rigid bodies to fixed (motion type 5), finding
them through the scenario's Forge menus (obje model -> hlmt physics model -> phmo); 22 bytes change (2 motion bytes and
the header digest), the map size does not. Candidate rebuilt: `ForgeGulch_20261211_v2`, content ID
5024FE822BAF4DAACBEC915BEEA363E6577A4153 (the 4BCE0A44 build is superseded). Check: Chateau from outside (fixed
camera points north, north-east and north-west of it) stands upright, and with every object inside a box round the
layout logged every 250 ms, none of the 593 objects moved over the logged minute except the player, and each sits at
its layout position (per piece type the same offset, the gap between the object's origin and the logged point) (`gulch-work\run-view2`, `run-track`).
Forge Cove's layouts Asylum, Paradiso and The Cage each use one of these two pieces: Forge Cove needs the same fix
(done 2026-12-11: "Forge Cove: fixed pieces and budget" below).

### Think Twice and Cyanic on Installation 08
Installation 08 rebuilt (tools\void-halo\build.sh, candidate `.local\glass-port\inst08\candidate\Installation08_20261211_v1`,
content ID BB64B9F23CAEA88944C3B03416E540FE52F4E5F1, not staged): its menus gain the dish door, the stock man cannon and
red/blue lights, and Impact's two asteroids (max 1, 2,000 each). donor.py had cleared the donor's whole Forge menu, so
void.cfg's asteroid line found nothing; the donor now keeps just the two asteroids for that copy. The asteroids on
Installation 08 are not yet checked in game (the Impacted asteroid problem is paused, user 2026-12-11).
convert_reach_layout.py changes: a source piece whose name matches two menu entries takes the entry of its own tag group
(Halo Online's ff_dish_antenna is both a scenery and a crate); quota maxima above 255 (Forge World's 300) are stored as
255, the most a saved layout's one-byte field holds.
- Think Twice: offset -60.32,-112.40,-68.77 (centre to x 60, y 0; lowest piece at z 5), 317 placements, 7,100/10,000.
- Cyanic: offset 78.25,-108.47,7.6 by the same rule, 351 placements, 7,468/10,000.
Check (PC port, candidate package, private user-data folder): Installation 08's list shows Installation 08, Cyanic,
Think Twice; each loads into Forge with edit mode and the budget bar. Re-saving a layout in game is not yet exercised.
Saves: `.local\forge-layouts\layouts\saves` (Chateau) and `saves-i8`; screenshots `.local\forge-layouts\evidence`.
Forge Gulch candidate with Chateau's pieces: `.local\forge-layouts\candidate\ForgeGulch_20261211_v2` (content ID
5024FE822BAF4DAACBEC915BEEA363E6577A4153 after the physics fix, not staged). Nothing is staged until the user's whole list is done.

## Relay (Halo 4) on Impacted — 2026-12-11
User 2026-12-11: Relay, the stock Halo 4 Impact layout, goes on Impacted as a standard Halo 3 saved layout. Source:
MCC Halo 4 `map_variants\ca_forge_bonanza_relay.mvar` (343 Industries). Reader: h4_forge_variant.py; converter:
convert_h4_layout.py (tools\warlock-conversion\snapshot\tools).
- Halo 4 map variant objects (verified on Relay): the quota index is the flattened (palette, entry) order of the Halo 4
  scenario's map variant palettes (H4EK ca_forge_bonanza.scenario, dumped with TagEdit); the variant is the index within
  the entry. Orientation: 20-bit up vector in Reach's encoding (reach_axes) and a 14-bit angle. Placement bit 0x20 =
  game-specific; physics in bits 6-7; team 8 = neutral; shape sizes u16 at 256 per world unit.
- Pieces: Halo 4's Forge Island set (fw_unsc_c_*) becomes Impacted's fi_ pieces, its bonanza structures Impacted's
  bonanza_ pieces (the same converted models), its man cannons Sandbox's stock Forge man cannon. Impact's two asteroids,
  part of Impact's level in Halo 4, are added as the Forge asteroid objects at their Halo 4 positions (Relay stands on
  the smaller one).
- Gameplay items are stock Halo 3. Halo 4 ordnance drop points (globals\ordnance_list order, matching
  megalo\object_lists\ordnances.txt) become placed Halo 3 weapons, the first entry of each drop list that has a Halo 3
  counterpart: scattershot -> shotgun, needler, sniper, rocket, and a Halo 4 list [LMG, sticky detonator, needler] ->
  brute shot (sticky detonator's closest Halo 3 counterpart; the LMG has none). Respawn times by weapon class (power
  weapons 120-180 s). Starting spawns: Halo 3 holds 20 per type, Relay has 63: free for all 8, teams 0/1 four each,
  teams 2/3 two each; Halo 4's infection starts become Halo 3's infection starting points (20 of them). Respawn points
  95 of Halo 3's 100. CTF flag stands, flag returns and flag-based respawn zones, King of the Hill hills (static) and
  oddball spawns map to their Halo 3 counterparts.
- Left out (no Halo 3 counterpart): Extraction's 26 crates, 5 site decals and 5 hill beacons; 31 kill/soft kill/soft
  safe volumes (Impacted keeps its own kill volume under the level); 4 anti-respawn zones; 3 cinematic cameras.
- Result: 384 placements, 2,291 of Impacted's 3,000 budget (pieces 5 each, man cannons 15, asteroids 600 each).
  Impacted's menu was widened for it (tools\impact-port\README.md): budget 3,000, piece limits 64, the man cannon.
- Map signature hash (found 2026-12-11): a saved layout's signature hash is the bitwise NOT of the CRC-32 of the
  base map header's 256-byte RSA signature at 0x36c..0x46c. When it does not match the map, the game lists and opens
  the layout but discards its objects and plays the map's own default layout (the first Relay builds, stamped with
  Sandbox's 0x59a2a65c, loaded as an empty Impacted: the player fell through where Relay stands and respawned on the
  grid; a pieces-only and a gameplay-only split loaded empty the same way). Sandbox, Forge Gulch, Forge Cove and
  Installation 08 keep Sandbox's signature (0x59a2a65c); Impacted is built in Valhalla's slot and carries its signature
  (0xa9494ae8). convert_h4_layout.py computes the hash from --map; convert_reach_layout.py refuses a --signature-hash
  that does not match its base map. (The Sandbox identity check in convert_reach_layout.py compares 0x344..0x444,
  which starts 40 bytes before the signature; it passes for Sandbox-signed maps either way.)
- Check (PC port, Impacted_20261211_v2 candidate, private user-data folder with the user's saves): Relay is listed under
  Impacted, loads into Forge, the player stands on its platforms at three positions, and the structure, towers,
  struts and man cannons are in place with an asteroid behind (`.local\impact\relay\work\relay4-sheet.png`), about
  30 FPS at each position.
- Menu check (forge1/forge3 runs): lobby "MAP: RELAY", "Edit Objects on Relay"; edit mode budget $709 (3,000 - 2,291);
  the weapons menu counts Relay's placed shotguns and snipers; Scenery holds "Cannon, Man" (14 of 16 left, $15) and
  both asteroids (0 left, $600 each).

## Quota table order and re-saving — 2026-12-11

- The game keeps one quota per Forge menu row of the base map (up to 256), ordered by the scenario's map variant
  palettes vehicles, weapons, equipment, scenery, teleporters, spawners, goals (scnr +0x1e8 + 12*k, k = 0,1,2,3,4,6,5),
  and reads each quota's run-time minimum/maximum by its position. Found from a Relay layout the game re-saved: its 242
  quotas followed that order exactly, one per menu row, with run-time minimum 0, run-time maximum and placed count
  equal to the number of that item placed, and spent = sum of price x run-time maximum.
- The converters had written only the quotas of items in use, in their own order. That loads, and the opening budget is
  right, but on the first edit the game recounts each menu row with the run-time limits of whatever quota sat at its
  position, so the budget jumped: Relay $709 -> $154 when one $2 rifle was placed (the Warthog row took a piece's 12,
  capped at 2; the Magnum row the arena walls' 9); Cyanic $2,582 -> $1,575.
- Fix: h3_saved_layout.native_quotas() builds the full table from the base map's menu (unused rows empty, each row's
  own limit and price) and repoints every object; both convert_reach_layout.py and convert_h4_layout.py call it. It
  refuses an item that is not on the menu, two quotas on one row and a price that differs from the menu.
- Check (Relay, PC port): opening budget $709, $707 after placing one $2 rifle, Save Changes -> overwrite -> saved;
  the game-written file holds the same table with the rifle counted (spent 2,293)
  (`.local\impact\relay\work\save4-sheet.png`).
- Re-saving on the PC port: a save installed as a STFS container file (how the 360 stores it, and how the user's five
  Reach layouts are installed) is mounted read-only by the port (content_manager.cpp, OpenH3M change 2026-11-26), so
  Save Changes ends in "SAVE FAILED" (log: "Attempted to open read-only file/dir for write"). A save installed as a
  folder (`...\00000001\<package name>\sandbox.map`, how the port stores layouts the game creates) is writable and
  Save Changes works; the folder needs no header file, the game lists it by the layout's own name. On a 360 the STFS
  packages are writable as usual.
- Menu maximum over 255 (found 2026-12-11 from the Cyanic re-save): the game takes each menu row's maximum modulo 256
  into the layout's one-byte field. Installation 08's menu copied Reach Forge World's limits, 300 for many pieces, so
  in game those pieces were capped at 44 and Cyanic's 45th large brace was dropped at load (the game counted 7,418
  spent where the file said 7,468: one brace at 50). ho2h3 (ForgePalette.cs) now caps copied limits at 255, and
  native_quotas() refuses a menu maximum outside 0..255 and a layout that places more of an item than its row allows.
- Check (Cyanic, Installation 08 v2, folder install): opening budget $2,582, $2,580 after placing a $2 rifle, saved;
  apart from the dropped brace the game-written table equals the converter's (`.local\forge-layouts\i8-work\csave-sheet.png`).

## Budgets raised and delivery — 2026-12-11

User 2026-12-11: "If you need to up budgets, do so. People may want to make modifications of baked in Forge variants."
The game takes the budget from the base map, not from the layout file (a Cyanic file stating 15,000 still showed
Installation 08's 10,000; the file's spent figure is also ignored and recounted). set_forge_budget.py sets it in a
finished map (only that value, optional item prices and the header digest change). Forge Gulch 1,500 -> 5,000 (Chateau
leaves 3,962); Impacted 3,000 -> 10,000, asteroids 2,000 each as on Installation 08 (Relay leaves 4,909); Installation 08
stays at Reach Forge World's 10,000 (user 2026-11-23; Think Twice leaves 2,900, Cyanic 2,532).

Staged: ForgeGulch_20261211_v3 (C8444691E4C3077D3A1D920B170B22C3FA80047E), Installation08_20261211_v3
(B9FA49FAE362CA20A01C3AAD8C55E9DDCEE33C23), Impacted_20261211_v3 (278435484508C5514C5B86B6C19588F265799D7B). The four
layouts are installed in the user's saves folder (C:\X360\OpenH3M\content\B13EBABEBABEBABE\4D5307E6\00000001\) as
folders, so Save Changes works on the PC port: Chateau usermap2528B6DCF63C1EFE0, Think Twice usermapABBA41EA679A53120,
Cyanic usermap3D8CF695688176520, Relay usermapD48689C082BFB4170. Their 360 STFS packages are the build outputs in
.local\forge-layouts\layouts\saves, saves-i8 and .local\impact\relay\saves.
Check, installed game in place: each map's list shows its layouts (Forge Gulch: Chateau, Hemorrhage; Installation 08:
Cyanic, Think Twice; Impacted: Relay), each loads into Forge with the budget above
(`.local\forge-layouts\installed-check\lists.png`, `installed-sheet.png`).

## The five 2026-10-23 Reach layouts on the installed maps — 2026-12-11

User 2026-12-11: "Roll all open tasks into this run." The user's installed Hemorrhage, Asylum, Pinnacle, Paradiso and
The Cage (STFS saves from 2026-11-26) are byte for byte the 2026-10-23 conversions above, made against the trial
candidates in work/forge-world/variants (forge_gulch.map 182 MB, forge_island.map 147 MB). The installed maps
(ForgeGulch from ForgeGulch_20261114_v1, ForceCove_20261114_v1) have other tag datums and smaller Forge menus, so in
game the layouts lost every object whose item the map does not hold under that datum: Hemorrhage 46 of 254, Asylum
222 of 390, Pinnacle 124 of 301, Paradiso 146 of 390, The Cage 186 of 383. They also carried the old quota table.
- Reconverted from the Reach sources (MCC haloreach\map_variants\hr_forgeWorld_<name>.mvar, read only; the same files
  by sha256) against the installed Forge Gulch v3 and Forge Cove with `convert_reach_layout.py --omit-missing-pieces`
  (Forge World pieces the map's menu lacks are left out and listed in the report). Result (reports in
  .local\forge-layouts\reach5): Hemorrhage 231 placements, left out 23 rocks (ff_rock_flat, _med_a, _med_b, _spire_a,
  _spire_b); Asylum 207, left out 183; Pinnacle 213, left out 88; Paradiso 287, left out 103; The Cage 252, left out
  131. Forge Cove's menu lacks 57 Forge World pieces these use (every ff_plat_*, most ramps, railings, rocks, walls 2x4
  and 2x2 window, tunnel 3x3, stair case, pyramid...).
- Adding the missing pieces does not fit the console's 157,286,400-byte map limit: Hemorrhage's five rocks on Forge
  Gulch v3 (stage_forge_layout_assets.py --reuse-pages, --known-names so Chateau's pieces are not imported twice) need
  6.6 MB of new model data and end 1.95 MB over (1.4 MB with the smallest working reserve); Forge Cove has 2.7 MB
  spare for 57 pieces. Open decision for the user.
- Installed as folders under the same package names (Save Changes works on the PC port); the user's old STFS files
  moved to .local\forge-layouts\user-saves-20261126; the new 360 STFS packages are .local\forge-layouts\reach5\saves.
- Check, installed game in place: Forge Gulch lists Chateau and Hemorrhage, Forge Cove lists Asylum, Paradiso, Pinnacle,
  The Cage; Hemorrhage loads with 4,510 of 5,000 free, Asylum with 1,257 of 1,500
  (`.local\forge-layouts\installed-check\reach5-sheet.png`).

## Forge Cove: fixed pieces and budget — 2026-12-11

The same two fixes as Forge Gulch, applied to the installed ForceCove_20261114_v1 (extracted with extract_live.py):
`fix_piece_physics.py --pieces ff_walkway_small_cover,ff_arena_window` (objects 0x29bd and 0x293b, physics models
0x900029c1 and 0x90002940, motion type 2 -> 5), then `set_forge_budget.py --budget 5000` (1,500 -> 5,000). The map
keeps its size (154,591,232 bytes) and its RSA signature (0x36c..0x46c); 68 bytes differ (the two motion bytes, the
budget, the header digests). Repackaged with build_dlc_live.py: ForceCove_20261211_v1, content ID
24ABA3E5CCA9627C7CC18F034F166C9496E594ED (sha256 f3fb593e...); staged in the game's DLC folder, ForceCove_20261114_v1
deleted. Work, reports and evidence: `.local\forge-layouts\cove-work`.
- The old Asylum STFS save (2026-10-23 conversion) crashed the PC port at load on this candidate (guest read of 0xEC):
  one of its quotas names a datum that is now a physics model. The reconverted saves above replace it.
- Check, with the reconverted saves (Asylum, Paradiso and The Cage each place one ff_walkway_small_cover; no layout
  places ff_arena_window). Candidate: Spartan.exe in place, private user-data folder with copies of the four Cove
  saves. Installed: `run_pc_port.py --installed C:/X360/OpenH3M --skip-install`. In both, each layout is listed under
  Forge Cove, opens in the lobby by name and loads into Forge (the benchmark log names the package); edit
  mode shows 5,000 minus the layout's spend: Asylum $4,757, Paradiso $4,421, The Cage $4,673 (each equal to its file)
  and Pinnacle $4,783 (its file says 221 spent, the game counts 217). Every object inside a box round the layout was
  logged every 250 ms for about 78 s: no Forge piece or scenery moved more than 5 cm, the walkways included; only
  weapons, equipment and vehicles settled (`cand-sheet.png`, `installed-sheet.png`, `track-summary.txt`).
- Renamed 2026-12-11 (user: "Force Cove is wrong", the name is Forge Cove, everywhere): the 24 name and description
  strings of forge_cove.mapinfo (the map list, lobby and package description read them), the four Cove layouts'
  descriptions ("adapted for Halo 3 on Forge Cove", in chdr and mapv; no checksum; reach5\*.bin, their reports and
  the installed folders) and the 360 STFS packages in reach5\saves (rebuilt with build_saved_layouts.py; Hemorrhage's
  comes out identical). The map file itself holds only its internal name forge_cove, unchanged. Package
  ForgeCove_20261211_v1, content ID 4D1093E51A0266EEA1A90087B5A1964B9BBD8F9A, staged; ForceCove_20261211_v1 deleted.
  Code finds the map by its ID 1731, not by name. The reach5 reports keep map_sha256 of the map they were converted
  against (the 2026-11-14 build; the fixes since change no menu row or price).
  Check, candidate (Asylum) and installed game in place (all four): the map list shows FORGE COVE, each layout's
  description reads "adapted for Halo 3 on Forge Cove", each loads into Forge with the budgets above, and no Forge
  piece moved over about 78 s of logging (`cove-work\installed-sheet-forgecove.png`, `track-summary.txt`).
- Later the same day Impacted was restaged as Impacted_20261211_v4 (59A323646CE641F6EF1B15F2014771951E4220E4) for its
  lighting (tools\impact-port\README.md, lighting sweep); nothing else in the map changed, and Relay still lists and loads.

## Room for every piece: Forge Gulch and Forge Cove — 2026-12-12

User 2026-12-12 ("Yes, both maps"): make room by shrinking the largest textures that are not on Forge pieces, add the
pieces the five Reach layouts still lacked, and reconvert the layouts with every piece.

- Rule used: halve (drop the top mip of) the biggest textures of the base map's ground, cliffs and plants, never a
  texture a Forge piece or other object model uses. Classification: a bitmap whose shaders any 'mode' tag references is a
  piece/object texture and stays; bitmaps used only by terrain (rmtr) shaders, the two 2048x2048 textures and the
  decorators were candidates. Multi-image bitmaps (the lens flare, 10521) are refused by the tool. New tool:
  `snapshot\tools\halve_textures.py` (top mip dropped in place, tiling checked by an untile/retile round trip,
  resource salt kept, local pages repacked).
- Forge Gulch: bitmaps 10304 and 10338 (2048x2048 DXT5 -> 1024x1024), 157,208,576 -> 153,448,448 bytes. Then
  Hemorrhage's 5 rocks added with stage_forge_layout_assets.py: 155,480,064 bytes, menu 153 -> 158 rows.
- Forge Cove: 22 bitmaps halved (10304, 10338, 10145, 10036, 10038, 10222, 10080, 10220, 10221, 10149, 10082, 10037,
  10118, 10033, 10144, 10117, 10079, 10194, 10362, 10365, 10147, 10219; 33.0 MB of texture data saved),
  154,591,232 -> 133,324,800 bytes. The Forge World pieces need the stock Lockout material prototype
  `levels\dlc\lockout\shaders\metal_wall_white_flat`, which Cove did not hold: copied with the new
  `snapshot\tools\add_stock_tags.py` (7 tags, +1.7 MB; added tags are unnamed, so its report lists their datums and
  stage_forge_layout_assets.py's new `--tag-names` option reads it). Then the 57 missing Forge World piece types (plus
  one more row) added: 154,898,432 bytes, menu 141 -> 199 rows. Console limit 157,286,400; both maps keep the saved
  layout signature 0x59a2a65c. Pieces are priced 4, limit 50 each; budget 5,000 on both.
- Layouts reconverted without `--omit-missing-pieces` into `.local\forge-layouts\reach6` (home names 'Forge Gulch' and
  'Forge Cove'): Hemorrhage 254 objects (was 231), Asylum 390 (207), Pinnacle 301 (213), Paradiso 390 (287), The Cage 383
  (252). No piece is left out; what is still excluded is Reach-only mode markers, Reach kill/safe volumes, redundant
  spawns pruned for the Halo 3 limit, Reach armor abilities and cinematic camera markers. Chateau refreshed against the
  new Gulch menu with refresh_saved_layout.py (placements unchanged, 158 quotas). STFS saves rebuilt with
  build_saved_layouts.py; package names unchanged, installed over the existing folders in
  `C:\X360\OpenH3M\content\B13EBABEBABEBABE\4D5307E6\00000001\`.
- Staged: ForgeGulch_20261212_v1 (78508BF7C087FF01D4DC554EEB2F594CE753C2F4) replacing ForgeGulch_20261211_v3, and
  ForgeCove_20261212_v1 (1DB5336392329250F983857CD64524A32F8EC8D2) replacing ForgeCove_20261211_v1; old ones deleted.
- Check, candidates: all six layouts load into Forge with the budget shown; the halved cliffs at Hemorrhage's start
  compared side by side with the 2026-12-11 shot look the same (`room\hemo-cliff-compare.png`, `room\gulch-new.png`,
  `room\cove-new.png`). Installed in place: both maps listed by name with their layouts, Chateau and Asylum load
  (`installed-0612-sheet.png`).
- Piece check, installed Forge Cove in place (the cove-work tracking scripts, copied to `.local\forge-layouts\reach6\track`
  with the new package and menu): every object inside each layout's box logged for about 68-78 s. Asylum 225 Forge
  pieces tracked, Paradiso 155, Pinnacle 131, The Cage 198: none moved more than 5 cm; only a few weapons settled
  (`reach6\track\installed-track-sheet.png`). Hemorrhage's 5 new rocks were seen loaded but not position-tracked.

## Impacted and Installation 08 restaged — 2026-12-12
- Impacted_20261212_v1 (CD87DBB3B792502F9D191C103F366B35D725EE64): the asteroids and the mining facility are fixed scenery
  at their Halo 4 places, not on the menu (tools\impact-port\README.md). Relay reconverted (382 placements, 1,091 of
  10,000) and installed (usermapD48689C082BFB4170).
- Kept map objects (same day): a saved layout lists the map's own placements and the converters marked all of them
  removed, so Relay hid Impacted's asteroids and facility (their level collision stayed). convert_h4_layout.py
  --keep-scenery keeps named map placements; Relay rebuilt with the three kept and reinstalled (sha256 18f4fe41...).
  Any future map with fixed, non-Forge scenery needs the same in its layouts' conversion.
- Installation08_20261212_v1 (E96D7264523751A139E9AF4AB663F195A515CF54): Awash's ten terrain pieces replace the asteroids
  (tools\void-halo\README.md). Think Twice (7,100) and Cyanic (7,468) reconverted and installed
  (usermapABBA41EA679A53120, usermap3D8CF695688176520).

## Man cannons a quarter turn off; Cyanic and Relay restaged — 2026-12-22
- User, checking Relay in MCC: "wrong rotation (they should point to the center)". Reach's ff_man_cannon_forge (normal, _light,
  _heavy) and Halo 4's fw_cannon_man launch along their own -x (render model marker `up`); Halo 3's man_cannon_forge launches along its
  +y (marker `lift_up`). Both converters copied the axes, a quarter turn off. Fixed in forge_variant_pose.man_cannon_axes,
  used by convert_h4_layout.py and convert_reach_layout.py. Launch angle differs too: Halo 3 about 45 degrees, Halo 4 30.
- User: "Let's try the current man cannon, but fix the rotation" (the stock Halo 3 cannon stays). Relay rebuilt (only its two
  cannons changed) and installed (sha256 9ecda493...). In game they face the center; the throw itself is the user's test.
- Think Twice, Paradiso, Pinnacle and The Cage reconverted and installed the same day: their seven cannons turned, plus one Paradiso
  Mongoose (the 2026-12-18 tie rule, forge_variant_pose.reach_axes); nothing else moved. Not run in game (user: "Fix. Deploy").
- Cyanic moved to Awash_20261222_v1 over its sunken island (tools\awash-port\README.md), 354 placements, installed
  (usermap3D8CF695688176520, sha256 8c851e6a...).

## Cyanic on Awash corrected — 2026-12-22
- Blocked teleporters: the pads had 0.25-0.28 units behind them. `convert_reach_layout.py --teleporter-out 0.2` moves two-way and
  receiver pads out along their exit facing. A test that warps the player onto a pad right after another teleport can show a
  false "Teleporter is blocked"; walk in and out instead.
- Dish antennas (4) leaned (user: they should be upright). Reach's ff_dish_antenna render model has a second node turned 90 degrees
  about z; matching raw collision points, which are in node space, missed it. The substitution is the identity, not a
  quarter turn. Of the Reach pieces Cyanic uses, only this one has a turned node: check node default rotations before
  measuring any new substitute.
- Installed with Awash_20261222_v3 (usermap3D8CF695688176520, sha256 b4ddb587...), 354 placements. Substitution table:
  `.local\forge-layouts\awash-cyanic\new\substitute3.json`; conversion: `layout.sh` beside it.
- A test user-data folder must hold one Awash package only: with v2 and v3 both present the game loaded v2.
