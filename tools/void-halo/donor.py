"""Void with the Halo campaign's warthog-run sky (user 2026-12-04: "Void will now be taking the lighting and skybox of the
last Halo 3 campaign level" / "specifically the sky/lighting I want is the warthog run at the end of the level" / Void only).
The 360 campaign map 120_halo.map is not on hand (multiplayer disc only), so the warthog run's own tags come from the H3EK
source of 120_halo. In that level the warthog run's zone sets (100/110/120) attach only sky 3 (sky_03), and its clusters
use the scenario's default camera effects (halo.camera_fx_settings) and atmosphere (halo.sky_atm_parameters).
This builds a small donor level, levels\test\voidhalo\voidhalo: Impacted's ground (BSP and lightmap, by reference) with
those four tags (sky, camera effects, atmosphere, chocolate mountain) and nothing else. It is compiled by the official tool
and converted to a 360 map (build.sh), then ho2h3 grafts the four tags into Void in place of Void's own (void.cfg).
Usage: donor.py"""
import sys
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\tombstone\tagedit')
import te
B = chr(92); wp = lambda *p: B.join(p)
T = wp('levels', 'test', 'voidhalo', 'voidhalo.scenario')
H = wp('levels', 'solo', '120_halo')
# Deep haze colour (user 2026-12-05, Installation 08: "you're right about the haze. Let's just get that appropriately
# colored"; stock-asset override for this map's atmosphere only): the level's own copy of halo.sky_atm_parameters with the
# fog colour of its grey/blue entries (0-4) replaced by HAZE_COLOR. Halo 3's fog (shaders\atmosphere_fx.hlsl_include)
# clamps heights below the sea level (-120) to zero, so the structure far below the glass floor (sky_03, z -100 to -970)
# is fully fogged and shows only the fog's own colour: the stock grey (0.882) came out pale blue-white (about 189,197,209
# on screen), while the haze around it is the sky's warm red (about 155,77,59 to 194,101,79 beside it in the edge views,
# .local\void-halo\thumb-points.txt). The engine keeps the fog's brightness (luminance) when its colour changes, so the
# colour sets only the hue and each entry's Intensity is scaled by HAZE_INTENSITY_SCALE for the brightness. Tuned from
# builds v5 (colour 0.882,0.194,0.101 alone: red clipped, a glowing peach) and v6 (same with intensity x 0.45: right in
# view 1, but 216,100,72 against 155,77,59 beside it in view 2), using the screen's measured response (about gamma 1.7),
# to match the haze beside it in view 2, the brightest unclipped view. Thinning the deep mist instead (Mie height scale /
# 20, build v4) changed nothing visible. Entries 5-6 (trench, ziggurat) are already red in stock; 7 (space) is off.
# Density, heights and the sun direction are stock. The stock tag stays as it is.
HAZE_COLOR = '0.882,0.219,0.127'
HAZE_INTENSITY_SCALE = 0.27
ATM = wp('levels', 'test', 'voidhalo', 'halo_inst08.sky_atm_parameters')
ops = [{'op': 'copy', 'from': wp(H, 'sky', 'halo.sky_atm_parameters'), 'to': ATM, 'overwrite': True}]
ops += [{'op': 'set', 'tag': ATM, 'field': 'Block:atmosphere settings[%d]/Color' % i, 'value': HAZE_COLOR} for i in range(5)]
ops += [{'op': 'set', 'tag': ATM, 'field': 'Block:atmosphere settings[%d]/Intensity' % i, 'value': str(round(v * HAZE_INTENSITY_SCALE, 4))}
        for i, v in enumerate((3, 4, 4, 3, 3))]
ops += [{'op': 'copy', 'from': wp('levels', 'test', 'impact', 'impact.scenario'), 'to': T, 'overwrite': True},
       {'op': 'clear', 'tag': T, 'block': 'Block:skies'}, {'op': 'add', 'tag': T, 'block': 'Block:skies', 'count': 1},
       {'op': 'set', 'tag': T, 'field': 'Block:skies[0]/sky', 'value': wp(H, 'sky', 'sky_03', 'sky_03.scenery')},
       {'op': 'set', 'tag': T, 'field': 'camera effects', 'value': wp(H, 'sky', 'halo.camera_fx_settings')},
       {'op': 'set', 'tag': T, 'field': 'atmospheric', 'value': ATM},
       {'op': 'set', 'tag': T, 'field': 'chocalate mountain', 'value': wp(H, 'halo.chocolate_mountain_new')},
       # the reflection map of the warthog run's first section (BSP 100); Void has none (void.cfg bsp_cubemap)
       {'op': 'set', 'tag': T, 'field': 'Block:structure bsps[0]/cubemap bitmap group reference', 'value': wp(H, '120_halo_120_bsp_100_cubemaps.bitmap')}]
for b in ('scenery', 'scenery palette', 'crates', 'crate palette', 'mv vehicle palette', 'mv weapon palette', 'mv equipment palette',
          'mv scenery palette', 'mv teleporters palette', 'mv goals palette', 'mv spawners palette'):
    ops.append({'op': 'clear', 'tag': T, 'block': 'Block:' + b})
# Awash's ten terrain pieces (user 2026-12-12: "Installation 08 will use terrain pieces from Awash", in place of Impact's two
# asteroids, which Installation 08 carried as Forge objects from 2026-12-11): the donor's scenery menu holds only these, so
# the converted donor carries their tags and void.cfg's forge_stock line copies them into Void's scenery menu
TERRAIN = ['terrain_cliff_lg', 'terrain_cliff_med', 'terrain_cliff_sm', 'terrain_flat_lg', 'terrain_flat_med', 'terrain_flat_sm',
           'terrain_hill_lg', 'terrain_hill_med', 'terrain_hill_sm', 'terrain_grass01']
ops.append({'op': 'add', 'tag': T, 'block': 'Block:mv scenery palette', 'count': len(TERRAIN)})
for i, n in enumerate(TERRAIN):
    ops += [{'op': 'set', 'tag': T, 'field': 'Block:mv scenery palette[%d]/name' % i,
             'value': wp('levels', 'test', 'awash', 'objects', n, n + '.crate')},
            {'op': 'set', 'tag': T, 'field': 'Block:mv scenery palette[%d]/display_name' % i, 'value': n}]
ops.append({'op': 'dump', 'tag': T, 'out': r'C:\Programming\GitHub\OpenH3M\.local\void-halo\dump\voidhalo_scn.txt'})
ops.append({'op': 'dump', 'tag': ATM, 'out': r'C:\Programming\GitHub\OpenH3M\.local\void-halo\dump\atm_inst08.txt'})
print(te.edit(ops)[-300:])
