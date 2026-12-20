"""A Halo 1 sky (sky tag -> its gbxmodel) as a Halo 3 sky object, the Halo 2 ports' route (Headlong, Turf): geometry
written as a JMS for `tool render <folder> draft`, sky.model and sky.scenery copied from Turf's sky and pointed at the new
render model, textures (the Halo 1 tags' own colour plates) and a MaterialSwap build-shader plan.

Geometry: every region's highest-detail geometry, Halo 1 triangle strips decoded (the General-101 toolset's way), texture
coordinates times the model's base map u/v scales, faces turned towards the centre (seen from inside). Size: Halo 1 sky
models are about ten times the size of Halo 3's (Boarding Action's star dome: radius 20,400 units; Halo 3's skies: 2,000
to 4,000), so positions are scaled by SCALE (0.1); the sky is drawn round the viewer either way, so only depth order with
the level matters.
Materials (Halo 1 shader -> original-disc Halo 3 option set; a sky is not lit, so every one glows by itself):
  chicago, alpha blend (star dome)     opaque self-illumination of its last map (the stars), Halo 1 map scale kept
  transparent generic, alpha blend     self-illumination with alpha blend (planets, moon): base and glow = the map
  chicago / generic, add               additive self-illumination (galaxy)
Usage: h1_sky.py <Halo 1 sky tag, no extension> <map folder under levels\\test> <plan.json> [sky folder, default sky]"""
import json, math, os, re, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\h1port\tagedit')
import h1tags, h1bitmap, te
BS = chr(92); wp = lambda *p: BS.join(p)
SKY, MAP, PLAN = sys.argv[1], sys.argv[2], sys.argv[3]
SCALE = 0.1
KIT = r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source'
FOLDER = sys.argv[4] if len(sys.argv) > 4 else 'sky'
REL = wp('levels', 'test', MAP, FOLDER)
DATA = os.path.join(KIT, 'data', REL)
GROUP = {'soso': 'shader_model', 'sotr': 'shader_transparent_generic', 'schi': 'shader_transparent_chicago',
         'scex': 'shader_transparent_chicago_extended', 'senv': 'shader_environment'}
BLACK = wp('shaders', 'default_bitmaps', 'bitmaps', 'color_black.bitmap')
DEF = wp('shaders', 'shader.render_method_definition')


def clean(path): return re.sub(r'[^a-z0-9_]+', '_', path.rsplit(BS, 1)[-1].lower()).strip('_')


sky = h1tags.read(SKY + '.sky')['Data']
model = sky['model']['path']
g = h1tags.read(model + '.gbxmodel')['Data']
us, vs = g['base map u scale'] or 1.0, g['base map v scale'] or 1.0
geoms = sorted({p['super high'] for r in g['regions'] for p in r['permutations'] if p['super high'] >= 0})
mats, verts, tris = [], [], []
for gi in geoms:
    for part in g['geometries'][gi]['parts']:
        si = part['shader index']; sh = g['shaders'][si]['shader']
        name = clean(sh['path'])
        if name not in [m[0] for m in mats]: mats.append((name, sh['group name'], sh['path']))
        mi = [m[0] for m in mats].index(name)
        v = part['uncompressed vertices']; base = len(verts)
        for x in v:
            verts.append((np.array(x['position']) * SCALE, np.array(x['normal']), (x['texture coords'][0] * us, 1 - x['texture coords'][1] * vs)))
        idx = [k for t in part['triangle data'] for k in (t['indices'], t['indices_1'], t['indices_2']) if k != -1]
        for k in range(len(idx) - 2):
            a, b, c = idx[k], idx[k + 1], idx[k + 2]
            if len({a, b, c}) < 3: continue
            P = [verts[base + i][0] for i in (a, b, c)]
            n = np.cross(P[1] - P[0], P[2] - P[0])
            if np.dot(n, sum(P) / 3) > 0: b, c = c, b          # face the centre
            tris.append((mi, base + a, base + b, base + c))
# every sky to Boarding Action's size (its dome 2,710 units after SCALE; Prisoner's raw model is 3.6 times larger)
fit = 2710.0 / max(np.linalg.norm(v[0]) for v in verts)
verts = [(p * fit, n, uv) for p, n, uv in verts]
os.makedirs(os.path.join(DATA, 'render'), exist_ok=True); os.makedirs(os.path.join(DATA, 'bitmaps'), exist_ok=True)
L = [';### VERSION ###', '8210', '', ';### NODES ###', '1', '', ';NODE 0', 'b_sky', '-1',
     '0.0000000000\t0.0000000000\t0.0000000000\t1.0000000000', '0.000000\t0.000000\t0.000000', '',
     ';### MATERIALS ###', str(len(mats)), '']
for k, (name, _, _) in enumerate(mats):
    L += [f';MATERIAL {k}', 'sky ' + name, f'({k + 1}) L5 sky 75', '']
L += [';### MARKERS ###', '0', '', ';### INSTANCE XREF PATHS ###', '0', '', ';### INSTANCE MARKERS ###', '0', '',
      ';### VERTICES ###', str(len(verts)), '']
for k, (p, n, uv) in enumerate(verts):
    L += [f';VERTEX {k}', '\t'.join('%.6f' % (x * 100) for x in p), '\t'.join('%.6f' % x for x in n), '1', '0', '1.0000000000', '1',
          '%.10f\t%.10f' % uv, '']
L += [';### TRIANGLES ###', str(len(tris)), '']
for k, (m, a, b, c) in enumerate(tris):
    L += [f';TRIANGLE {k}', str(m), f'{a}\t{b}\t{c}', '']
for sec in ('SPHERES', 'BOXES', 'CAPSULES', 'CONVEX SHAPES', 'RAGDOLLS', 'HINGES', 'CAR_WHEEL', 'POINT_TO_POINT', 'PRISMATIC', 'BOUNDING SPHERE'):
    L += [f';### {sec} ###', '0', '']   # empty physics sections JMS 8210 expects
open(os.path.join(DATA, 'render', 'sky.jms'), 'w', newline='\n').write('\n'.join(L))
# materials and textures
plan, textures = [], {}
def tex(path):
    n = clean(path); textures[n] = path; return wp(REL, 'bitmaps', n + '.bitmap')
for name, group, path in mats:
    d = h1tags.read(path + '.' + GROUP[group])['Data']
    maps = [m for m in d.get('maps', []) if m['map']['path']]
    blend = d['framebuffer blend function']['value']
    last = maps[-1]; su = last['map u scale'] or 1.0; sv = last['map v scale'] or 1.0
    if group == 'schi' and blend == 0:            # star dome: opaque glow of the star map
        o = [0, 0, 0, 0, 0, 0, 1, 0]
        P = [{'name': 'base_map', 'bitmap': BLACK}, {'name': 'self_illum_map', 'bitmap': tex(last['map']['path']), 'scale_x': su, 'scale_y': sv}]
    elif blend == 0:                               # planet, moon: glow with alpha blend
        o = [0, 0, 0, 0, 0, 0, 1, 3]
        P = [{'name': 'base_map', 'bitmap': tex(last['map']['path'])}, {'name': 'self_illum_map', 'bitmap': tex(last['map']['path'])}]
    else:                                          # galaxy: additive glow
        o = [0, 0, 0, 0, 0, 0, 1, 1]
        P = [{'name': 'base_map', 'bitmap': BLACK}, {'name': 'self_illum_map', 'bitmap': tex(last['map']['path']), 'scale_x': su, 'scale_y': sv}]
    P += [{'name': 'self_illum_color', 'color': [1, 1, 1]}, {'name': 'self_illum_intensity', 'real': 1.0}]
    plan.append({'tag': wp(REL, 'shaders', name + '.shader'), 'definition': DEF, 'options': o + [0] * 5, 'params': P})
json.dump(plan, open(PLAN, 'w'), indent=1)
for n, path in textures.items():
    rel = path + '.bitmap'; d = h1tags.read(rel)['Data']
    img = h1bitmap.colorplate(rel) if len(d['bitmaps']) == 1 else None
    if img is None or img.shape[0] < 2: img = h1bitmap.page(rel, 0, d)
    im = Image.fromarray(img); im = im.convert('RGB') if img[..., 3].min() == 255 else im
    im.save(os.path.join(DATA, 'bitmaps', n + '.tif'), compression='tiff_lzw')
te.edit([{'op': 'copy', 'from': wp('levels', 'test', 'turf', 'sky', 'sky.model'), 'to': wp(REL, 'sky.model'), 'overwrite': True},
         {'op': 'copy', 'from': wp('levels', 'test', 'turf', 'sky', 'sky.scenery'), 'to': wp(REL, 'sky.scenery'), 'overwrite': True},
         {'op': 'set', 'tag': wp(REL, 'sky.model'), 'field': 'render model', 'value': wp(REL, FOLDER + '.render_model')},
         {'op': 'set', 'tag': wp(REL, 'sky.scenery'), 'field': 'Struct:object[0]/model', 'value': wp(REL, 'sky.model')}])
print('sky', model, 'materials', [m[0] for m in mats], 'vertices', len(verts), 'triangles', len(tris), 'textures', len(textures),
      'radius', round(max(np.linalg.norm(v[0]) for v in verts)))
