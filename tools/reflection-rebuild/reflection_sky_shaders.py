"""MaterialSwap build-shader plan for Reflection's sky from Halo 2 Ivory Tower (make_h2_sky.py), as Tombstone's sky
(tools\\map-review\\speed-review\\tombstone_sky_shaders.py): Halo 3 render-method options of the original disc only.
Everything outside is self-lit at a moderate intensity: no lighting cost, and no material bright enough to bloom
(user 2026-11-28: the Reach backdrop's glare; keep the outside cheap).
Usage: reflection_sky_shaders.py <plan.json> [dome intensity] [skyline intensity]"""
import json, sys
BS = chr(92)
B = BS.join(['levels', 'test', 'reflection', 'sky', 'bitmaps', ''])
S = BS.join(['levels', 'test', 'reflection', 'sky', 'shaders', ''])
BLACK = BS.join(['shaders', 'default_bitmaps', 'bitmaps', 'color_black.bitmap'])
D = BS.join(['shaders', 'shader.render_method_definition'])
DOME = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
CITY = float(sys.argv[3]) if len(sys.argv) > 3 else 0.6
ILLUM = [0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0]        # self-lit, opaque
ILLUM_ADD = [0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0]    # self-lit, additive (haze glow)
ILLUM_ALPHA = [0, 0, 0, 0, 0, 0, 1, 3, 0, 0, 0, 0, 0]  # self-lit, alpha blend (moon, cloud sheets)


def illum(name, opts, bitmap, intensity, base=BLACK, extra=()):
    return {'tag': S + name + '.shader', 'definition': D, 'options': opts, 'params': [
        {'name': 'base_map', 'bitmap': base}, {'name': 'self_illum_map', 'bitmap': B + bitmap + '.bitmap'},
        {'name': 'self_illum_color', 'color': [1, 1, 1]}, {'name': 'self_illum_intensity', 'real': intensity}, *extra]}


plan = [
    illum('sky_dome', ILLUM, 'sky_dome', DOME),
    illum('ivory_sky', ILLUM_ADD, 'ivory_sky', 0.35 * DOME),
    illum('moon', ILLUM_ALPHA, 'moon', DOME, base=B + 'moon.bitmap'),
    illum('clouds_low', ILLUM_ALPHA, 'clouds', 0.8 * DOME, base=B + 'clouds_low_mask.bitmap'),
    illum('cyclotron_clouds', ILLUM_ALPHA, 'dcr_cloudtile', 0.8 * DOME, base=B + 'cyclotron_clouds.bitmap'),
    illum('exterior_light_metal', ILLUM, 'dark_metal', CITY),
    illum('nm_building_slopedface', ILLUM, 'nm_building_slopedface', CITY),
    illum('panel_long', ILLUM, 'panel_long_flat', CITY),
    illum('long_metal_grey_panels', ILLUM, 'nm_metal_grey_panels', CITY),
    illum('park_glass_opaque', ILLUM, 'park_glass_opaque_dif', CITY),
]
json.dump(plan, open(sys.argv[1], 'w'), indent=1)
print('planned', len(plan))
