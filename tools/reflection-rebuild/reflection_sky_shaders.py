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
CITY = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
ILLUM = [0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0]        # self-lit, opaque
ILLUM_ADD = [0, 0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0]    # self-lit, additive (haze glow)
ILLUM_ALPHA = [0, 0, 0, 0, 0, 0, 1, 3, 0, 0, 0, 0, 0]  # self-lit, alpha blend (moon, cloud sheets)


def illum(name, opts, bitmap, intensity, base=BLACK, extra=()):
    return {'tag': S + name + '.shader', 'definition': D, 'options': opts, 'params': [
        {'name': 'base_map', 'bitmap': base}, {'name': 'self_illum_map', 'bitmap': B + bitmap + '.bitmap'},
        {'name': 'self_illum_color', 'color': [1, 1, 1]}, {'name': 'self_illum_intensity', 'real': intensity}, *extra]}


# Sky layers as Halo 2 has them (sky_two_alpha_clouds / sky_one_alpha_env_illum, opacity 1): the dome and the bowl under
# the horizon (ivory_sky) are opaque; the moon and the cloud layers blend by their masks. (ivory_sky was a 35% additive
# glow until 2026-11-29, so the bowl was nearly invisible.)
plan = [
    illum('sky_dome', ILLUM, 'sky_dome', DOME),
    illum('ivory_sky', ILLUM, 'ivory_sky', DOME),
    illum('moon', ILLUM_ALPHA, 'moon', DOME, base=B + 'moon.bitmap'),
    illum('clouds_low', ILLUM_ALPHA, 'clouds', 0.8 * DOME, base=B + 'clouds_low_mask.bitmap'),
    illum('cyclotron_clouds', ILLUM_ALPHA, 'dcr_cloudtile', DOME, base=B + 'cyclotron_clouds.bitmap'),
]
# the fade sheets under the camera (make_h2_sky.py FOG_DEPTHS)
plan.append(illum('fog_layer', ILLUM_ALPHA, 'fog_layer', DOME, base=B + 'fog_layer.bitmap'))
# skyline: the pre-lit textures of bake_h2_prelit.py, one sun-facing and one shaded shader per Halo 2 material
for m in ('exterior_light_metal', 'dark_metal', 'nm_building_slopedface', 'panel_long', 'long_metal_grey_panels', 'park_glass_opaque'):
    for v in ('lit', 'shade'):
        plan.append(illum(m + '_' + v, ILLUM, m + '_' + v, CITY))
json.dump(plan, open(sys.argv[1], 'w'), indent=1)
print('planned', len(plan))
