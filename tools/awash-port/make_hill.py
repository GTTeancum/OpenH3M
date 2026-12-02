"""PROTOTYPE: H2A Forge terrain piece "Terrain Hill, Large" (fw_stone_terrain_hill_lg) as a Halo 3 Forge object, official
tools only (the Destiny poster recipe, tools\\asset-library\\destiny_poster\\build.py):
  geometry  export_object.py (Foundry import of the H2A model: render 12,196 tris, collision 5,980, physics 3,656) ->
            data\\levels\\test\\awash\\objects\\terrain_hill\\{render,collision,physics}\\terrain_hill.jms -> H3EK tool render
            (draft) / collision / physics
  material  H2A's three-layer blended terrain (dirt x15, gravel x15, grass x20 over a per-piece blend map) as a copy of stock
            Last Resort zan_beach_blend.shader_terrain (Halo 3's own blended terrain): layers 0-2 = H2A's, layer 3 off
            (blend alpha 0). Textures reduced: layer colour 2048 -> 512, layer normals 1024 -> 512, blend 512. H2A's 4096
            macro normal map has no Halo 3 terrain slot and is left out. Layer tiling: H2A's own 'scale uniform' functions.
  object    copies of stock Sandbox sand_block_flat .model / .crate (a Forge piece that stays where placed)
Usage: make_hill.py"""
import os, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\tombstone\tagedit')
import te
B = chr(92); wp = lambda *p: B.join(p)
K = Path(r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source'); TEX = Path(r'C:\Programming\GitHub\OpenH3M\.local\h2a\tex')
LOG = Path(r'C:\Programming\GitHub\OpenH3M\.local\awash')
O = wp('levels', 'test', 'awash', 'objects', 'terrain_hill')
env = dict(os.environ); env['TEMP'] = env['TMP'] = str(K / 'temp')
def tool(*a):
    r = subprocess.run([str(K / 'tool.exe'), *a], cwd=K, env=env, stdin=subprocess.DEVNULL, capture_output=True, creationflags=0x08000000)
    out = (r.stdout + r.stderr).decode('latin-1'); (LOG / ('hill-' + a[0] + '.log')).write_text(out)
    print(a[0], 'rc', r.returncode, [l.strip()[:160] for l in out.splitlines() if 'ERROR' in l or 'FATAL' in l][:3])
D = K / 'data' / 'levels' / 'test' / 'awash' / 'objects' / 'terrain_hill' / 'bitmaps'; D.mkdir(parents=True, exist_ok=True)
def save(src, name, size, normal=False, alpha_zero=False):
    im = Image.open(TEX / (src + '_00_00.tga')).convert('RGBA')
    if normal:
        a = np.asarray(im).astype(np.float32) / 127.5 - 1
        z = np.sqrt(np.clip(1 - a[..., 0] ** 2 - a[..., 1] ** 2, 0, 1))
        im = Image.fromarray(np.clip(np.dstack([a[..., 0], a[..., 1], z]) * 127.5 + 127.5, 0, 255).astype(np.uint8), 'RGB')
    elif alpha_zero:
        a = np.asarray(im).copy(); a[..., 3] = 0; im = Image.fromarray(a, 'RGBA')
    else:
        im = im.convert('RGB')
    if max(im.size) > size: im = im.resize((size, size), Image.LANCZOS)
    im.save(D / (name + '.tif'))
save('fw_ground_dry_dirt_01_diffuse', 'hill_dirt', 512); save('fw_ground_dry_dirt_01_normal', 'hill_dirt_zbump', 512, normal=True)
save('fw_ground_greygraveldir_diffuse', 'hill_gravel', 512); save('fw_ground_greygraveldir_normal', 'hill_gravel_zbump', 512, normal=True)
save('fw_grass_terrain_diffuse', 'hill_grass', 512); save('fw_grass_terrain_normal', 'hill_grass_zbump', 512, normal=True)
save('fw_stone_terrain_hill_blend', 'hill_blend', 512, alpha_zero=True)
tool('bitmaps', wp(O, 'bitmaps'))
bm = lambda n: wp(O, 'bitmaps', n + '.bitmap')
SH = wp(O, 'shaders', 'fw_stone_terrain_hill.shader_terrain'); P = 'Struct:render_method[0]/Block:parameters[%d]/'
def tile(i, scale):   # H2A's 'scale uniform' function (constant <scale>), the same 32-byte function data in Halo 3
    f = np.float32(scale).tobytes().hex()
    return [{'op': 'clear', 'tag': SH, 'block': P % i + 'Block:animated parameters'},
            {'op': 'add', 'tag': SH, 'block': P % i + 'Block:animated parameters', 'count': 1},
            {'op': 'set', 'tag': SH, 'field': P % i + 'Block:animated parameters[0]/type', 'value': '2'},
            {'op': 'set', 'tag': SH, 'field': P % i + 'Block:animated parameters[0]/Struct:function[0]/data',
             'value': '01240000' + f + '0000803f00000000000000006f12833a6f12033b00000000'}]
ops = [{'op': 'copy', 'from': wp('levels', 'multi', 'zanzibar', 'shaders', 'zan_beach_blend.shader_terrain'), 'to': SH, 'overwrite': True}]
for i, n in ((0, 'hill_dirt'), (1, 'hill_gravel'), (2, 'hill_grass'), (6, 'hill_dirt_zbump'), (10, 'hill_gravel_zbump'), (11, 'hill_grass_zbump'), (12, 'hill_blend')):
    ops.append({'op': 'set', 'tag': SH, 'field': P % i + 'bitmap', 'value': bm(n)})
for i, s in ((0, 15), (6, 15), (1, 15), (10, 15), (2, 20), (11, 20)):
    ops += tile(i, s)
te.edit(ops)
tool('render', O, 'draft'); tool('collision', O); tool('physics', O)
SB = wp('objects', 'levels', 'dlc', 'sandbox', 'sand_block_flat', 'sand_block_flat')
MO, CR = wp(O, 'terrain_hill.model'), wp(O, 'terrain_hill.crate')
te.edit([{'op': 'copy', 'from': SB + '.model', 'to': MO, 'overwrite': True},
         {'op': 'set', 'tag': MO, 'field': 'render model', 'value': wp(O, 'terrain_hill.render_model')},
         {'op': 'set', 'tag': MO, 'field': 'collision model', 'value': wp(O, 'terrain_hill.collision_model')},
         {'op': 'set', 'tag': MO, 'field': 'physics_model', 'value': wp(O, 'terrain_hill.physics_model')},
         {'op': 'copy', 'from': SB + '.crate', 'to': CR, 'overwrite': True},
         {'op': 'set', 'tag': CR, 'field': 'Struct:object[0]/model', 'value': MO}])
print('hill done', sorted(p.name for p in (K / 'tags' / 'levels' / 'test' / 'awash' / 'objects' / 'terrain_hill').glob('*.*')))
