"""MaterialSwap build-shader plan: Reflection's Reach glass (HREK levels\\solo\\m52\\shaders\\glass\\*.shader_glass) as Halo 3
shaders (user 2026-11-28: "port Reach's shader proper" instead of the frosted stock Sidewinder glass).

Halo 3 has no glass render method; the same terms exist in the ordinary shader: albedo default (base x detail x albedo
colour), Cook-Torrance material, dynamic environment mapping, alpha blend. Reach's values (reach_shader_values / the
'adgt' function data, decoded 2026-11-28; colours are stored B,G,R):
  glass_zen_cheap (also _breakable, _curved_reflection, _reflection_ceiling: identical settings): base glass_zen_cheap
    (pale green, alpha 0.33) x6, detail glass_zen_detail x20, albedo alpha x2, diffuse 10, analytical specular 0.1,
    environment specular 10, roughness 0.01, env roughness offset 0.3, env tint (214,151,67), opacity fresnel 1/3/0
  glass_zen_high_opacity: base glass_window_dirty, detail glass_streaks_detail_subdued x0.5, diffuse 1, analytical 1,
    environment 30, roughness 1, env offset 0.5, env tint (237,215,174), fresnel 2/6/0
  glass_breakable_zen: base glass_zen_bar_horiz_dif, detail glass_zen_zen_detail x8, albedo (36,36,36) alpha 0.8,
    diffuse 1, analytical 0.1, environment 5, roughness 0.1, env offset 0.6, env tint (21,57,65), fresnel 1/3/0
Not in Halo 3: Reach's view-angle opacity (opacity fresnel) and the cube-map roughness offset; the bump maps are Reach
normal maps (left out for now). Written over the kit's grey placeholders of the same names (placeholder_shaders.py),
which the kit structure already uses, so they reach the Halo 3 cache and the basis port.
Usage: reach_glass_shaders.py <plan.json>"""
import json, sys
BS = chr(92)
B = BS.join(['levels', 'test', 'reflection', 'glass', 'bitmaps', ''])
S = BS.join(['levels', 'test', 'reflection', 'shaders', ''])
D = BS.join(['shaders', 'shader.render_method_definition'])
GLASS = [0, 0, 0, 0, 1, 2, 0, 3, 0, 0, 0, 0, 0]   # albedo default, no bump, cook_torrance, dynamic env, alpha blend


def rgb(b, g, r): return [r / 255, g / 255, b / 255]


def glass(name, base, base_scale, detail, detail_scale, albedo, diffuse, analytical, env, rough, env_tint):
    return {'tag': S + name + '.shader', 'definition': D, 'options': GLASS, 'params': [
        {'name': 'base_map', 'bitmap': B + base + '.bitmap', 'scale_x': base_scale, 'scale_y': base_scale},
        {'name': 'detail_map', 'bitmap': B + detail + '.bitmap', 'scale_x': detail_scale, 'scale_y': detail_scale},
        {'name': 'albedo_color', 'color': albedo},
        {'name': 'diffuse_coefficient', 'real': diffuse},
        {'name': 'analytical_specular_contribution', 'real': analytical},
        {'name': 'environment_map_specular_contribution', 'real': env},
        {'name': 'roughness', 'real': rough},
        {'name': 'env_tint_color', 'color': env_tint}]}


# Window glass, seen straight through (user 2026-11-29: the view outside was "muddy"): Reach's opacity fresnel (1/3/0)
# makes this glass all but invisible head-on and reflective only at a glancing angle. Halo 3 has no view-angle opacity,
# so Reach's diffuse 10 and environment 10 drew at every angle as a milky, patterned film over the whole view. The
# head-on case is the one that matters for a window: diffuse 1.5 and environment 2 (Reach's values / ~6).
cheap = dict(base='glass_zen_cheap', base_scale=6, detail='glass_zen_detail', detail_scale=20, albedo=[1, 1, 1], diffuse=1.5,
             analytical=0.1, env=2, rough=0.01, env_tint=rgb(67, 151, 214))
plan = [glass(n, **cheap) for n in ('glass_zen_cheap', 'glass_zen_cheap_breakable', 'glass_zen_cheap_curved_reflection',
                                    'glass_zen_cheap_reflection_ceiling')]
plan.append(glass('glass_zen_high_opacity', 'glass_window_dirty', 1, 'glass_streaks_detail_subdued', 0.5, [1, 1, 1], 1, 1, 30, 1,
                  rgb(174, 215, 237)))
plan.append(glass('glass_breakable_zen', 'glass_zen_bar_horiz_dif', 1, 'glass_zen_zen_detail', 8, rgb(36, 36, 36), 1, 0.1, 5, 0.1,
                  rgb(65, 57, 21)))
json.dump(plan, open(sys.argv[1], 'w'), indent=1)
print('planned', len(plan))
