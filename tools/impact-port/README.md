# Impacted (from Halo 4's Impact) -> original Xbox 360 Halo 3

Name, user 2026-12-04: "Since this will not be a 1:1 port of Halo 4's Impact, it will now be called Impacted". The
shown name and the package name are Impacted; the internal names (tag folder levels\test\impact, map file impact.map,
this folder) stay impact.

User request, 2026-12-04: "convert Halo 4's Impact. Keep its scenery items, but all other items should be Halo 3's. The
world geometry itself can go. Reuse void's skybox, give it the same starting treatment for spawns and the grid."

Source: Halo 4 Editing Kit (H4EK.7z, read only), Impact = `levels\multi\ca_forge_bonanza`. Original map by 343 Industries
(Halo 4, 2012); this project's adaptation to Xbox 360 Halo 3 / OpenH3M. Void's sky: ElDewrito's Void canvas
(`levels\multi\void\void\void\sky_void`, Reach Advanced Multiplayer package), whose materials are Bungie's Halo: Reach
M45 sky_corvette set.

## What is kept and what is not (user override of the stock-asset policy, scope: Impact)
- Kept from Impact: its Forge scenery and structure items.
  - ff_scenery: 24 props (barricades, crates and containers, sandbags, cone, pallets, stool). The folding chair is left
    out (user 2026-12-04: "Folding chair can go away.").
  - ff_structure: Impact's 23 own pieces (fw_bonanza_*: corridors, buildings, silos, console, core, centre floor cap)
    and its 7 asteroid rocks, converted; and its Forge Island/Forge World building set (fw_unsc_c_*), which is the same set
    of models as the 99 Forge Island pieces already converted for Awash (dish: identical collision, physics and imposter
    sizes, render model within 32 bytes). Those are reused, not rebuilt (levels\test\awash\objects). The door (animated)
    is left out, as on Awash.
- Halo 3's own: weapons, vehicles, equipment, teleporters, goals, spawners (Last Resort's lists, limits and prices), and
  three gameplay objects of the stock scenery menu (fusion coil, propane tank, permanent grav lift). Halo 3's
  decorative crates, barrels and barriers give way to Impact's.
- Not taken: Impact's world geometry (user), Halo 4 gadgets/armor abilities/ordnance/objectives/Dominion objects, the
  invisible blocker walls (palette 12), and palettes 13-16 ("thorage": later cross-map additions from other Halo 4 maps).

## Route (official tools, as Awash)
1. `dump_h4.py .local\impact\temp levels\multi\ca_forge_bonanza\ca_forge_bonanza.scenario` + `pieces.py`: Impact's Forge palettes read with the H4EK's own ManagedBlam; piece list
   `.local\impact\pieces.txt`; piece tag folders extracted into the minimal kit copy `.local\forge-compare\H4EK`.
2. Awash's piece route with settings `AWASH_KIT=.local\forge-compare\H4EK AWASH_WORK=.local\impact AWASH_LEVEL=impact`
   (`AWASH_COLLISION_MAX=3000 AWASH_PHYSICS_SIMPLE=3000`, as for buildings): `launch.py export_object.py -- --list
   .local\impact\pieces.txt`, `materials.py` (materials and textures extracted and inventoried), `make_pieces.py <names>`.
   Shared change: holograms and light shafts (the console screens, the core) take the glowing grid's plasma template with
   their colour map as the mask ('glow'); every Halo 4 piece gets the flat bump detail.
3. `sky_source.py` + `build_sky.py` (Void's sky, below), `void_lighting.py` (Void's look, below), `make_level.py`
   (level), `scenario.py`, `forge_names.py`.
4. `tools\map-review\speed-review\bake.py levels\test\impact\impact impact high --workers 8 --blob 164` (full quality, not
   draft: user 2026-12-04 "don't do a draft"), then `build.sh <package>`.

## Void's sky (build_sky.py)
Void's sky only exists in Void's ho2h3-converted map, so it is read again from the package and rebuilt with the H3EK:
geometry by ho2h3 `objexport ... mode:<render model>` (new: render models), 25 textures by ho2h3 `bitmprobe`, each
material's constants and animated functions by ho2h3 `animprobe`. Each H3EK shader takes the Halo 3 option set Void's
own conversion chose for that material and the same values; scrolling functions are copied byte for byte.
Function data is put in the kit's stored form (build_sky.py `to_kit`): Halo Online's 0x10 flag bit and its bytes 20-27
cleared, and periodic functions (the three glass flashes' jitter and the vein ring's wander) written as the kit's 112-byte
block (record, record, default record), as the stock lightning and plasma_wall shaders store them. In Halo Online's short
form the kit reset the periodic record on save and the flashes would not have pulsed.
Textures are stored as Void stores them (build_sky.py `void_bitmap`): Void's own format and colour curve per texture, read
from its converted map, and the same pixel values (checked by exporting every kit tag, `tool export-bitmap-tga`). Left to
its 'choose best' setting the kit had compressed all of them, marked some linear and re-encoded their pixels from sRGB to
linear (level 64 became 14), which dimmed the planet's white-blue rim and its masks against Void. Void's linear textures
take the kit's 'Blend Map (linear for terrains)' usage, which stores the bytes as given; its xRGB textures take 'force
PRETTY' (bytes kept, curve sRGB, which the converter reads with the 360's gamma fetch as xRGB is read). The converter
applies that gamma fetch to colour formats only, so Void's five xRGB monochrome textures (vein ring, sun flare, glass
flashes and glow) are stored as uncompressed colour: same values, same reading, about 4 MB more texture memory.

## Void's look (void_lighting.py, sky_lights.py)
User 2026-12-04: "Why build it as a totally different looking map" / "Build it as Impact. Don't go taking shortcuts". Impact
takes Void's own lighting settings, read from Void's converted map (ho2h3 `fielddump`), written into Impact's own tags:
- camera exposure: levels\test\impact\impact.camera_fx_settings with Void's values (exposure 3.5 fixed, range -6..6,
  bloom 1.2/0.2/0.2, bling length 128, ...). The game stores the auto-exposure screen brightness as its base-2 log
  (kit 0.035 = game -4.8365, checked against Valhalla's tag).
- haze: levels\test\impact\impact.sky_atm_parameters with Void's (45_aftship) values; kit and game units match (checked
  against Heretic's tag).
- object lighting and performance settings: stock Valhalla (riverworld) tags, the ones Void itself uses.
- sky lights: Void's sky model's 104 sky lights and its default lightprobe (object lighting).
Not yet carried: the haze's weather effect, Reach's floating space debris (m45_corvette_space_junk: three mesh particles,
30 fragments each, in a tube round the camera). Its three particle models are built (debris_models.py: ho2h3 objexport
pmdf:, `tool import-particle-model`; the JMI is version 8210, a count, then one folder per variant holding render\*.jms,
found by trial). The particles and the effect are not built: Void's converted values include Reach-only random inputs and a
near-fade value of 10,000 (Reach stores the inverse; 0 intended) that in Halo 3 would hide every fragment, so whether Void
itself shows the debris is to be checked in game first.

## Level (make_level.py)
No Impact geometry. Awash's sky box (+sky, about 5,600 x 5,600 units, -547 to +887) bounds the level; an invisible
collision-only catch floor at -100 stops dropped Forge objects; one kill volume under the whole level with its top at
-60 (scenario.py). The grid (Awash's glowing Forge World grid) is placed at the origin, top at 0; 8 starting points and
16 respawn points in a ring on it, as Awash.

## Converter (shared, narrow)
material_importer.py: Impacted's sky shaders (levels\test\impact\sky\shaders) leave the Last Resort slot's Resuscitation sky route
for the stock-materials exact-template route the rest of the map uses. On the old route the stock donor sky shader's own
animations stayed in place of the sky's (Last Resort's animated orange colour and 3-15 intensity made the vein ring bright
orange; the vein scrolling and glass flashes were lost); on the exact route the built map holds Void's values and animations
(checked with ho2h3 fielddump on the built map). The Headlong and Turf session widened the same condition to their sky folders (2026-12-04).
scenario_forge.py publishes Impact's authored labels as Awash's; build_scenario_checkpoint.py gives impact.map Awash's
16 MiB staging allowance; build_dlc_payload.py: ('zanzibar', 'impact', 'Impacted', 1764).

## Status
Staged 2026-12-04: Impacted_20261204_v2, content ID F8F0C8986EFAF4D23F2E7D98562A077899F381B5, map ID 1764, in
C:\X360\OpenH3M\content\0000000000000000\4D5307E6\00000002 (replaced v1, deleted). Checked in the PC port: the candidate and then the installed copy in place
(opened through the game's menu) load, spawn on the grid and run at about 30 FPS with Void's sky. Floor: Awash's glowing
line grid (user 2026-12-04, chosen over Void's glass tiles from a side-by-side).

Restaged 2026-12-05 for a new menu picture only (user: "ensure none of these maps have the grid in the thumbnail"):
Impacted_20261205_v1, content ID 14903FED0C8958C00051CB9C587CA3B8A01217B3, map ID 1764, replacing Impacted_20261204_v2
(deleted); its map file is byte-identical to v2's. The picture is a --nohud capture from 0.5 units inside the grid's edge
(+/-17.55 at z 0) looking out, with no grid in frame (.local\impact\preview.png, camera points
.local\impact\thumb-points.txt). Seen in the map list and lobby from the installed copy
(.local\void-halo\evidence\thumbnails-installed.png).

Forge test (2026-12-04, v1 installed, then the v2 candidate): every one of Impact's 54 pieces in the Scenery menu placed one
at a time (held in front of the camera against the grid, photographed, deleted): each appears, shows its textures and is
counted by the budget. Contact sheets: .local\impact\evidence\placetest. v1's props and rocks rendered near black: their
Halo 4 colour maps are stored gamma-encoded ("xRGB"), and the kit's TGA export decodes those to linear (container_diff: stored
median 26, TGA 3 = 255 x (26/255)^2.2), while the structures' maps are stored linear and export unchanged. Fix (v2):
materials.py records each bitmap's stored curve (bitmap-curves.json, kit ManagedBlam), and make_pieces.py takes gamma-stored
colour maps from `tool export-bitmap-dds` (raw stored data) instead of the TGA. Rocks 13 -> 63, sandbags 22 -> 82 (median),
structures unchanged; seen in game: .local\impact\evidence\dark-pieces-before-after.png. Shaded sides stay dim: objects
here take their fill light from Void's default lightprobe (DC about 0.1, Void's own dark space sky), as on Void.
Not yet done: Void's floating space debris; walking on or into the pieces (collision); the Forge Island building set in
the teleporter menu (reused from Awash; its gamma-stored maps, e.g. fw_unsc_c_decals_diffuse, fw_unsc_c_tiles_006_diff,
fw_unsc_c_smallpipes2_diff, are still the dark TGA decodes, on Awash too).

## Asteroids as Forge objects, and Relay (2026-12-11) — closed
Superseded on 2026-12-12 (next sections): the asteroids are fixed map scenery, not Forge objects. The user closed the
Forge-asteroid items the same day ("Since we won't be using asteroids as forge any longer, those items can be closed and
cleaned up"); their test folders, the layout converter's --add option and the PC large-object hold were removed. Kept
below as history.

User 2026-12-11: Impact's two large asteroids become Forge objects on Impacted and Installation 08 ("a big budget cost
and a max of 1 each"; full render detail, collision cut to about 10k). asteroids.py builds them from Impact's main BSP
(render 76,415 and 45,318 triangles, collision 9,999 and 10,000 faces, convex physics blocks); scenario.py lists them in
the scenery menu, one each, a fifth of the budget apiece (Installation 08: 2,000 of 10,000, void.cfg).

Vanishing at distance. Placed more than about 60 units from the camera, every converted piece disappeared, the
asteroids included (the objects existed: the map-track log listed them at their placed positions). The cause: every
piece's .model was copied from stock Sandbox's sand_block_flat (make_pieces.py), and with it sand_block_flat's
"model object data" bounding sphere (radius 0.752). With the model's own disappear distance 0, Halo 3's tool sets the
fade from that radius (begin fade 60 x radius, disappear 80 x radius): the built map held 45.13 / 60.17 for all 193
converted pieces, while stock objects hold their own (a Scorpion 155 / 165). The bigger level stub tried first (bake
stub squares in the sky box's corners, make_level.py: cluster bounds now span the sky box) did not change it.
Fix: fix_model_radius.py (tools\awash-port) sets each piece's model object data to its render model's bounds (centre,
half the diagonal), and make_pieces.py now does the same for every new piece. Fades now follow size as for stock
objects: the large asteroid 146 x 80 (about 11,700 units), a 1x1 Forge Island platform 70 units. Seen in game:
blocks at 80 and 120 units and both asteroids 240 and 300 units away (before: only the 45-unit block); those pictures
(.local\impact\asteroid-test) were deleted in the 2026-12-12 cleanup. Awash's pieces had the same 60-unit fade; fixed
in Awash_20261211_v1 (tools\awash-port\README.md).

Menu for Relay: Forge budget 3,000 (from Awash's 700; Halo 3's own Sandbox allows 4,500), building pieces (Forge Island
set, Impact's structures) up to 64 each (Relay uses up to 42 of one ramp), and Sandbox's stock Forge man cannon
(man_cannon_forge, limit 16, price 15; Halo 4's man cannons become it). Relay itself: convert_h4_layout.py, see
tools\warlock-conversion\FORGE-VARIANTS.md.

Staged 2026-12-11: `Impacted_20261211_v3`, content ID 278435484508C5514C5B86B6C19588F265799D7B, replacing
Impacted_20261205_v1 (deleted). Adds the two asteroids as Forge objects and the Relay menu above; Forge budget then raised
to 10,000 (as Installation 08; user: "If you need to up budgets, do so. People may want to make modifications of baked
in Forge variants"), so each asteroid is 2,000 and Relay leaves 4,909 for edits. v3 is the v2 build with the budget and
the two asteroid prices set by tools\warlock-conversion\snapshot\tools\set_forge_budget.py (scenario.py now says 10,000,
so a rebuild gives the same values).

## Lighting sweep (2026-12-11)
User 2026-12-11: "Impacted needs a brighter lighting sweep. Compare against Relay in Halo 4 screenshots. I know we can't get
the same lighting fidelity, but matching brightness/color tone is important. Find a good mix of light and shadow color. I
don't think we should have that harsh of contrast because Halo 3 probably can't handle it."
- Cause: pieces out over open space take their light from the sky render model's default lightprobe, which was Void's: flat,
  green-leaning, and about a tenth of a stock map's (DC 0.08/0.11/0.11 against Valhalla's 1.2, at Impact's fixed exposure
  3.5). Relay looked dark and olive.
- Halo 4's own lighting for the map (H4EK levels\multi\ca_forge_bonanza\post_fx\ca_forge_bonanza.authored_light_probe,
  extracted from the read-only kit archive into .local\forge-compare\H4EK): two near-white lights (1,1,1 and
  0.93/0.97/0.98), camera-space (Halo 3 has no equivalent), shadowed sides keep 30% of direct light.
- New tool tools\warlock-conversion\snapshot\tools\set_default_lightprobe.py builds the probe from a fill colour, one light
  colour and its direction (facing = fill + light, side = fill + light/3, away = fill - light/3) and writes it into a
  finished map (render_model +0xF4, found by the kit tag's current values; size unchanged), so trials need no rebuild.
- Five in-game trials of Relay from the same spot (.local\impact\light-sweep\sheet1-3.png; the first panel of sheet1/3 is
  the old look): brighter levels washed out the tops; warm or neutral light left the pieces tan, so the light is cool-neutral
  and the fill blue. Chosen: fill 0.15/0.22/0.35, light 0.28/0.30/0.32 from (-0.5, 0.25, 0.83) (near-white lit faces,
  blue-grey shaded sides at about a third to a half of the lit side; .local\impact\light-sweep\probe-chosen.json).
  sky_lights.py now writes the same probe into the kit tag, so a rebuild matches. Sky lights (the grid's bake), exposure
  and haze unchanged; the sky itself (Void's green nebula) is unchanged.
- Staged: Impacted_20261211_v4, content ID 59A323646CE641F6EF1B15F2014771951E4220E4, replacing Impacted_20261211_v3
  (deleted). Checked from the installed copy in place: Relay listed, loads with the new light, 4,909 left for edits
  (.local\impact\light-installed). Not seen on the Xbox 360.

## Asteroids and mining facility as fixed scenery; asteroids off the Forge menu (2026-12-12)
User 2026-12-12 (supersedes the Forge asteroids above): "Impacted will have its two stock asteroids in their stock place, no
Forging. Installation 08 will use terrain pieces from Awash" and "The building on Impacted's asteroid will also be
implemented, also not forgable. Build in whatever way works."
- asteroids.py builds asteroid_main, asteroid_second and mining_facility (Impact's facility in the pit of the main asteroid:
  227 BSP instances, 110,866 triangles, rendered in draft because the PRT pass asserted, compute_prt.cpp #492; AWASH_NO_PRT).
  Each is a render-only scenery object (a copy of stock isolation_collision_walls.scenery, lighting policy Dynamic, so no
  lightmap entry), placed by scenario.py at its Halo 4 position (the centre of its bounds). The scenery menu lost the two
  asteroid rows (59 rows).
- Their collision is level geometry (make_level.py: collision-only, invisible, 28,250 of the level's 32,767 surfaces;
  asteroids 7,000 faces each, facility 15,970), not the objects' own. Three things were found on the way:
  1. the single node pointed along +Z, so it carried a 90-degree turn: the render drew upright but the collision lay on its
     side (the bone now points along +Y; identity rest pose). Probably also why the Forge asteroids fell and why grabbing
     one put the camera inside it.
  2. the official tool builds a collision model's Havok shape only from a mesh with no open edges: asteroid_main (400 after
     decimation) and the facility (10,177 open, 5,980 ambiguous) got none, and players fell through them. Both are now
     sealed (solidify, voxel remesh, decimate; SEALED in asteroids.py).
  3. as object collision models with Havok shapes of 10,000-20,000 surfaces, standing on any of the three and then being
     moved by the test tool crashed the game (write into code from its memory pool, guest 821143A0). Stock Halo 3 never
     gives an object's collision shape more than 287 surfaces (every stock MP map surveyed), so the collision moved into
     the level.
- The Forge grid and the spawn ring moved from the origin, where the facility now stands (the grid cut through its tower),
  to (80, 130), open space between the two asteroids (scenario.py GRID_XY).
- Checks, PC port (.local\forge-layouts\asteroid-fix\runs):
  - a player dropped onto the facility roof, asteroid_second and asteroid_main lands on each at the source heights
    (facility -1.0, asteroid_second -2.5), no crash (solid4-sheet.png);
  - from the second asteroid the main asteroid and the facility stand where Halo 4 has them;
  - Relay looks the same from the same spots before and after the change (relay-before-after.png);
  - installed copy in place: a player stands among Relay's pieces on asteroid_second for over 2 minutes without fault
    (stand1).
- Crash with Relay loaded, investigated the same evening (runs in .local\forge-layouts\asteroid-fix\runs):
  - Relay removed the three objects. A Halo 3 saved layout lists every object the map itself places, and the converters
    marked all of them removed (right for stock Forge maps, whose own placements are menu items). With Relay loaded the
    asteroids and the facility were not drawn, while their collision (level geometry) stayed: the player stood on an
    invisible rock (fix1-3 sheets: sky and planet where the rock should be).
  - Fix: convert_h4_layout.py --keep-scenery asteroid_main,asteroid_second,mining_facility keeps those three placements
    (h3_saved_layout keep_scenario: occupied, scenario-placed, not removed, no quota, at the map's position). Relay
    rebuilt and reinstalled (usermapD48689C082BFB4170\sandbox.map, sha256 18f4fe41...); inst-keep shows both asteroids and
    the facility with Relay loaded.
  - The crash itself came from the test tool: it moved the player by calling the game's placement routine from the frame
    hook, which runs inside the water renderer, mid-frame. 4 of 112 logged test runs with forced moves crashed within a
    second of a move, on four maps (Forge Gulch, Penance, Beaver Creek, Impacted), never in ordinary play. map_benchmark.cpp
    now queues the move and the Forge per-player update (game thread, simulation step) carries it out, falling back to
    the old direct call after 2 s outside Forge with a log warning. With the private build: fix1-3, keep1 and inst-keep
    all completed, every move through the Forge update, no crash. Five clean runs do not prove the old 1-in-28 rate gone;
    the program with this change is not deployed to C:\X360\OpenH3M. Private copy:
    C:\Programming\GitHub\OpenH3M\.local\forge-layouts\asteroid-fix\bin\Spartan.exe (rebuilt without the removed
    large-object hold).
- Staged: Impacted_20261212_v1, content ID CD87DBB3B792502F9D191C103F366B35D725EE64, replacing Impacted_20261211_v4
  (deleted). Relay reconverted against it (382 placements, 1,091 of 10,000) and installed in the user's saves
  (usermapD48689C082BFB4170).


## 2026-12-22: asteroid and base removed, slate gray pieces, start brightening

- User: "Let's drop the asteroid with the base that's on Impacted." The main asteroid and the mining facility are gone, with
  their collision (`scenario.py` FIXED, `make_level.py`). The second asteroid stays: Relay stands on it.
- The building pieces are Impact's near-white slate gray (`tools/awash-port/slate.py`, `regray.py`). They are Awash's own tags;
  Impacted's stronger, bluer light needs its own mix, so `build.sh` swaps that into the shared textures for the kit build and
  restores Awash's afterwards, under the lock `.local/awash/pieces.lock`.
- Start brightening: the camera's exposure was a fixed value it could only creep towards, so a match opened almost black and
  climbed for over 8 seconds. `void_lighting.py` now lets it get there at once. Left: the game's own fade-in at spawn (about
  1.6 s, HUD included), then object light easing up slightly for a few seconds.
- Relay re-saved (`relay_build.sh`, `--keep-scenery asteroid_second`; 382 placements, 1,091 of 10,000).
- Staged: Impacted_20261222_v1, content ID A306F8FCA1786CFCA7E964DD5F133C6D09CF3459, replacing Impacted_20261212_v1 (deleted).
  Relay installed (usermapD48689C082BFB4170, sha256 9ecda493..., same day's man cannon fix: tools\warlock-conversion\FORGE-VARIANTS.md). PC port only; not run on an Xbox 360.
