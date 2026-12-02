"""Awash level materials as Halo 3 shaders (official tools only):
  textures  H2A kit `tool export-bitmap-tga` (.local\\h2a\\tex) -> reduced TIFs in the H3EK data folder -> H3EK `tool bitmaps`
            (the H2A normal map is two-channel: its blue channel is rebuilt; "_zbump" makes the H3 tool treat it as a normal map)
  shaders   TagEdit (ManagedBlam) copies of stock Last Resort (zanzibar) sky shaders with Awash's textures in their maps:
            islands <- terrain_islands, treecard/treeline <- trees_palms, clouds <- clouds_puffy,
            foam <- island_water_edges (halogram), ocean <- zanzibar_water_awesome (stock water, unchanged)
Usage: make_shaders.py"""
import os, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\tombstone\tagedit')
import te
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\awash-port')
import h2a_tex
B = chr(92)
TEX = Path(r'C:\Programming\GitHub\OpenH3M\.local\h2a\tex')
K = Path(r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source')
BM = 'levels' + B + 'test' + B + 'awash' + B + 'bitmaps'
SH = 'levels' + B + 'test' + B + 'awash' + B + 'shaders' + B
Z = 'levels' + B + 'multi' + B + 'zanzibar' + B
D = K / 'data' / 'levels' / 'test' / 'awash' / 'bitmaps'; D.mkdir(parents=True, exist_ok=True)
# source texture -> (H3 bitmap name, max size)
TEXTURES = {
    'ca_forge_ravine_island_diff': ('awash_islands', 512),
    'ca_forge_ravine_islands_normal': ('awash_islands_zbump', 512),
    'ca_forge_forge03_treecard_diff': ('awash_treecard', 512),
    'ca_forge_forge03_treeline_diff': ('awash_treeline', 1024),
    'ca_forge_forge03_sky_clouds_diff': ('awash_clouds', 256),
    'ca_ravine_wave_foam': ('awash_foam', 256),
}
for src, (name, size) in TEXTURES.items():
    if 'zbump' not in name:   # colour: the TGA export is linear, re-encode to gamma (h2a_tex.py)
        im = h2a_tex.colour(TEX / (src + '_00_00.tga'), size, keep_alpha=True)
        if np.asarray(im)[..., 3].min() == 255: im = im.convert('RGB')
        im.save(D / (name + '.tif')); print(name, im.size, im.mode); continue
    im = Image.open(TEX / (src + '_00_00.tga')).convert('RGBA')
    if 'zbump' in name:
        a = np.asarray(im).astype(np.float32) / 127.5 - 1
        z = np.sqrt(np.clip(1 - a[..., 0] ** 2 - a[..., 1] ** 2, 0, 1))
        rgb = np.dstack([a[..., 0], a[..., 1], z]) * 127.5 + 127.5
        im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), 'RGB')
    s = min(1.0, size / max(im.size))
    if s < 1: im = im.resize((max(1, int(im.size[0] * s)), max(1, int(im.size[1] * s))), Image.LANCZOS)
    if im.mode == 'RGBA' and np.asarray(im)[..., 3].min() == 255: im = im.convert('RGB')
    im.save(D / (name + '.tif')); print(name, im.size, im.mode)
env = dict(os.environ); env['TEMP'] = env['TMP'] = str(K / 'temp')
r = subprocess.run([str(K / 'tool.exe'), 'bitmaps', BM], cwd=K, env=env, stdin=subprocess.DEVNULL, capture_output=True, creationflags=0x08000000)
out = (r.stdout + r.stderr).decode('latin-1'); (Path(r'C:\Programming\GitHub\OpenH3M\.local\awash') / 'bitmaps.log').write_text(out)
print('bitmaps rc', r.returncode, out.strip().splitlines()[-1][-200:] if out.strip() else '')
bm = lambda n: BM + B + n + '.bitmap'
P = 'Struct:render_method[0]/Block:parameters[%d]/bitmap'
ops = [
    {'op': 'copy', 'from': Z + 'sky' + B + 'shaders' + B + 'terrain_islands.shader', 'to': SH + 'fw_forgemap03_islands.shader', 'overwrite': True},
    {'op': 'set', 'tag': SH + 'fw_forgemap03_islands.shader', 'field': P % 0, 'value': bm('awash_islands')},
    {'op': 'set', 'tag': SH + 'fw_forgemap03_islands.shader', 'field': P % 4, 'value': bm('awash_islands_zbump')},
    {'op': 'copy', 'from': Z + 'sky' + B + 'shaders' + B + 'clouds_puffy.shader', 'to': SH + 'fw_forgemap03_clouds.shader', 'overwrite': True},
    {'op': 'set', 'tag': SH + 'fw_forgemap03_clouds.shader', 'field': P % 7, 'value': bm('awash_clouds')},
    {'op': 'copy', 'from': Z + 'sky' + B + 'shaders' + B + 'island_water_edges.shader_halogram', 'to': SH + 'fw_forgemap03_foam.shader_halogram', 'overwrite': True},
    {'op': 'set', 'tag': SH + 'fw_forgemap03_foam.shader_halogram', 'field': P % 0, 'value': bm('awash_foam')},
    {'op': 'copy', 'from': Z + 'shaders' + B + 'zanzibar_water_awesome.shader_water', 'to': SH + 'fw_forgemap03_ocean.shader_water', 'overwrite': True},
    # sea floor seen through the water (prepare_h3_scene.py): stock dark grey
    {'op': 'copy', 'from': B.join(['levels', 'shared', 'shaders', 'simple', 'brown_grey_dark.shader']), 'to': SH + 'awash_seafloor.shader', 'overwrite': True},
]
for n, t in (('treecard', 'awash_treecard'), ('treeline', 'awash_treeline')):
    ops += [{'op': 'copy', 'from': Z + 'sky' + B + 'shaders' + B + 'trees_palms.shader', 'to': SH + f'fw_forgemap03_{n}.shader', 'overwrite': True},
            {'op': 'set', 'tag': SH + f'fw_forgemap03_{n}.shader', 'field': P % 0, 'value': bm(t)}]
print(te.edit(ops)[-200:])
