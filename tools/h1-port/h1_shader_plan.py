"""Halo 1 shaders of the ported levels -> Halo 3 material plan (MaterialSwap build-shader) and the source textures.

For every material in the <name>_materials.json files (h1_level.py): reads the Halo 1 shader tag and maps it to the
closest Halo 3 option set that exists on the original Xbox 360 disc (.local\\headlong\\disc-shader-opts.txt):
  shader_environment   base map; primary detail map (Halo 1's double/biased multiply = Halo 3's default albedo, detail
                       x2); 'blended' types blend two detail maps by the base map's alpha = Halo 3 detail_blend; bump
                       map (Halo 1 height map, imported as 'Bump Map (from Height Map)' via the *_bump name); alpha test
                       against the base map; self-illumination map with Halo 1's primary on colour; reflection cube map
                       -> Halo 3 per-pixel environment (stock dark_gray reflection image), base alpha as specular mask.
                       Where Halo 1 combines more of these than one disc option set allows, the order of precedence is
                       alpha test, self-illumination, blended detail, reflection.
  shader_transparent_generic  (glowing light panels) additive self-illumination of its first map.
  shader_transparent_glass    alpha-blended, reflective (as the Halo 2 ports' glass).
Collision-only materials (coll_*) get a plain material (never drawn).
Textures: each Halo 1 bitmap tag's own colour plate (the artist's source image stored in the tag) written as TIFF to the
Halo 3 kit data folder, for `tool bitmaps`.
Usage: h1_shader_plan.py <map folder under levels\\test> <plan.json> <materials.json>..."""
import numpy as np
import json, os, re, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h1tags, h1bitmap
BS = chr(92)
MAP, PLAN, SRC = sys.argv[1], sys.argv[2], sys.argv[3:]
KIT = r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source'
DATA = os.path.join(KIT, 'data', 'levels', 'test', MAP, 'bitmaps'); os.makedirs(DATA, exist_ok=True)
DISC = set(open(r'C:\Programming\GitHub\OpenH3M\.local\headlong\disc-shader-opts.txt').read().split())
ENV_MAP = BS.join(['objects', 'bitmaps', 'reflection_maps', 'dark_gray.bitmap'])
GROUP = {'senv': 'shader_environment', 'sotr': 'shader_transparent_generic', 'sgla': 'shader_transparent_glass',
         'schi': 'shader_transparent_chicago', 'scex': 'shader_transparent_chicago_extended', 'swat': 'shader_transparent_water'}
bitmaps = {}   # (Halo 1 bitmap tag, as bump) -> Halo 3 name


def clean(path):
    return re.sub(r'[^a-z0-9_]+', '_', path.rsplit(BS, 1)[-1].lower()).strip('_')


def bitmap(path, bump=False):
    key = (path, bump)
    if key not in bitmaps:
        name = clean(path) + ('' if not bump or clean(path).endswith('bump') else '_bump')
        if name in bitmaps.values():
            name = clean(path.rsplit(BS, 2)[0]) + '_' + name
        bitmaps[key] = name
    return BS.join(['levels', 'test', MAP, 'bitmaps', bitmaps[key] + '.bitmap'])


glows = {}   # Halo 3 name -> (base, illumination map, its scale, on colours)


def glow(base, illum, s, colours):
    name = clean(base) + '_glow_' + clean(illum)
    glows[name] = (base, illum, s, colours)
    return BS.join(['levels', 'test', MAP, 'bitmaps', name + '.bitmap'])


def scale(s): return s if s else 1.0
def col(c): return [c['R'], c['G'], c['B']]
def ref(v): return v['path'] if isinstance(v, dict) and v.get('path') else ''


def opts(o):
    o = list(o) + [0]*(13-len(o))
    assert '_'.join(map(str, o[:10])) in DISC, o
    return o


def senv(d):
    P = []; base = ref(d['base map']); kind = d['shader environment type']['value']; alpha_test = d['flags_1'] & 1   # shader_environment's own flags (alpha tested); 'flags' is the base shader's
    if base: P.append({'name': 'base_map', 'bitmap': bitmap(base), 'bitmap_flags': 1, 'filter_mode': 4})
    det1, det2 = ref(d['primary detail map']), ref(d['secondary detail map'])
    if det1:
        s = scale(d['primary detail map scale']); P.append({'name': 'detail_map', 'bitmap': bitmap(det1), 'scale_x': s, 'scale_y': s})
    bump = ref(d['bump map'])
    if bump:
        s = scale(d['bump map scale'])
        P.append({'name': 'bump_map', 'bitmap': bitmap(bump, True), 'bitmap_flags': 1, 'filter_mode': 4, 'scale_x': s, 'scale_y': s})
    illum = ref(d['map'])
    cube = ref(d['reflection cube map']) and max(d['perpendicular brightness'], d['parallel brightness']) > 0
    if alpha_test and base:
        o = [0, 1, 1]; P.append({'name': 'alpha_test_map', 'bitmap': bitmap(base)})
    elif illum:
        o = [0, 1, 0, 0, 0, 0, 1]; s = scale(d['map scale'])
        if base:
            # Halo 1 lights the base map with the illumination map's channels (red primary, green secondary, blue
            # plasma, each times its on colour): base x (lightmap + glow). Halo 3's simple self-illumination adds its map
            # instead, so the map is that product, baked (glow(); 2026-12-19: Chiron's fluorescent panels showed the
            # red channel mask as red light, user marks 7 and 10)
            P += [{'name': 'self_illum_map', 'bitmap': glow(base, illum, s, [col(d[k + ' on color']) for k in ('primary', 'secondary', 'plasma')])},
                  {'name': 'self_illum_color', 'color': [1, 1, 1]}, {'name': 'self_illum_intensity', 'real': 1.0}]
        else:
            P += [{'name': 'self_illum_map', 'bitmap': bitmap(illum), 'scale_x': s, 'scale_y': s},
                  {'name': 'self_illum_color', 'color': col(d['primary on color'])}, {'name': 'self_illum_intensity', 'real': 1.0}]
    elif kind in (1, 2) and det1 and det2:
        o = [1, 1]; s = scale(d['secondary detail map scale'])
        P.append({'name': 'detail_map2', 'bitmap': bitmap(det2), 'scale_x': s, 'scale_y': s})
    elif cube:
        o = [0, 1, 0, 1, 1, 1]
        P += [{'name': 'environment_map', 'bitmap': ENV_MAP}, {'name': 'env_tint_color', 'color': col(d['perpendicular color'])},
              {'name': 'specular_coefficient', 'real': 0.15},
              {'name': 'environment_map_specular_contribution', 'real': round(max(d['perpendicular brightness'], d['parallel brightness']), 3)}]
    else:
        o = [0, 1]
    return opts(o), P


def sotr(d):
    m = d['maps'][0] if d['maps'] else None
    P = [{'name': 'self_illum_map', 'bitmap': bitmap(ref(m['map']))}] if m and ref(m['map']) else []
    # Halo 1's tint colour, where set (Chiron's car_greenlight: the green light strip inside each teleporter alcove drew
    # white without it, user 2026-12-18)
    tint = col(d['tint color']) if 'tint color' in d else [0, 0, 0]
    P += [{'name': 'self_illum_color', 'color': tint if max(tint) > 0 else [1, 1, 1]}, {'name': 'self_illum_intensity', 'real': 1.0}]
    return opts([0, 0, 0, 0, 0, 0, 1, 1]), P


def sgla(d):
    P = []
    for f in ('diffuse map', 'bump map'):
        if f in d and ref(d[f]):
            P.append({'name': 'base_map' if f == 'diffuse map' else 'bump_map', 'bitmap': bitmap(ref(d[f]), f == 'bump map')})
    P += [{'name': 'environment_map', 'bitmap': ENV_MAP}, {'name': 'env_tint_color', 'color': [1, 1, 1]}]
    return opts([0, 1, 0, 0, 1, 1, 0, 3]), P


plan, seen, report = [], set(), []
for src in SRC:
    info = json.load(open(src))['materials']
    for name, m in info.items():
        if m['kind'] == 'sky' or name in seen: continue
        seen.add(name)
        tag = BS.join(['levels', 'test', MAP, 'shaders', name + '.shader'])
        if m['kind'] == 'collision':
            plan.append({'tag': tag, 'definition': 'shaders\\shader.render_method_definition', 'options': opts([0]), 'params': []}); continue
        g = GROUP[m['group']]
        d = h1tags.read(m['shader'] + '.' + g)['Data']
        o, P = {'shader_environment': senv, 'shader_transparent_generic': sotr, 'shader_transparent_glass': sgla}[g](d)
        plan.append({'tag': tag, 'definition': 'shaders\\shader.render_method_definition', 'options': o, 'params': P})
        report.append((name, g, '_'.join(map(str, o[:8]))))
json.dump(plan, open(PLAN, 'w'), indent=1)
written = 0
for (path, bump), name in bitmaps.items():
    rel = path + '.bitmap'; d = h1tags.read(rel)['Data']
    img = h1bitmap.colorplate(rel) if len(d['bitmaps']) == 1 and d['type']['value'] == 0 else None
    if img is None or img.shape[0] < 2: img = h1bitmap.page(rel, 0, d)
    im = Image.fromarray(img); im = im.convert('RGB') if img[..., 3].min() == 255 else im
    if bump: im = im.convert('L')
    im.save(os.path.join(DATA, name + '.tif'), compression='tiff_lzw'); written += 1
def plate(rel):
    d = h1tags.read(rel)['Data']
    img = h1bitmap.colorplate(rel) if len(d['bitmaps']) == 1 and d['type']['value'] == 0 else None
    return img if img is not None and img.shape[0] >= 2 else h1bitmap.page(rel, 0, d)
for name, (base, illum, s, colours) in glows.items():
    b = plate(base + '.bitmap')[..., :3].astype(float) / 255; m = plate(illum + '.bitmap')[..., :3].astype(float) / 255
    h, w = b.shape[:2]; ys = (np.arange(h) * s * m.shape[0] / h).astype(int) % m.shape[0]; xs = (np.arange(w) * s * m.shape[1] / w).astype(int) % m.shape[1]
    m = m[ys][:, xs]; light = sum(m[..., k:k + 1] * np.array(colours[k]) for k in range(3))
    Image.fromarray((np.clip(b * light, 0, 1) * 255).astype(np.uint8)).save(os.path.join(DATA, name + '.tif'), compression='tiff_lzw'); written += 1
for r in report: print(*r)
print('materials', len(plan), 'textures', written)
