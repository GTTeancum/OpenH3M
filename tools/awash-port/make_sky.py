"""Awash's own sky as a Halo 3 sky object (official tools only), replacing the stock Last Resort sky of the first prototype.
  geometry  export_object.py (Foundry import of H2A levels\\sway\\ca_forge_skybox03\\ca_forge_skybox03 -> render JMS in
            data\\levels\\test\\awash\\sky\\render\\awash_sky.jms) -> H3EK `tool render levels\\test\\awash\\sky`
  textures  H2A ca_forge_forge03_sky_diff (2048x512 -> 1024x256). H2A's other dome texture (ca_ravine_sky_dome_diff) is not
            in the H2A MP kit.
  shaders   (TagEdit copies of stock Last Resort sky shaders) fw_forgemap03_sky <- sundisk (self-illuminated base map, made
            opaque), ca_ravine_skybox_gradient <- skydome (constant colour), fw_forgemap03_clouds <- clouds_puffy
  object    copies of stock levels\\multi\\zanzibar\\sky\\sky.model / sky.scenery pointing at the new render model; the
            scenario's sky is set to it.
Usage: make_sky.py"""
import os, subprocess, sys
from pathlib import Path
from PIL import Image
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\tombstone\tagedit')
import te
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\awash-port')
import h2a_tex
B = chr(92); wp = lambda *p: B.join(p)
K = Path(r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source')
TEX = Path(r'C:\Programming\GitHub\OpenH3M\.local\h2a\tex')
SKY = wp('levels', 'test', 'awash', 'sky'); ZS = wp('levels', 'multi', 'zanzibar', 'sky')
env = dict(os.environ); env['TEMP'] = env['TMP'] = str(K / 'temp')
def tool(*a):
    r = subprocess.run([str(K / 'tool.exe'), *a], cwd=K, env=env, stdin=subprocess.DEVNULL, capture_output=True, creationflags=0x08000000)
    out = (r.stdout + r.stderr).decode('latin-1'); (Path(r'C:\Programming\GitHub\OpenH3M\.local\awash') / ('sky-' + a[0] + '.log')).write_text(out)
    errs = [l for l in out.splitlines() if 'ERROR' in l or 'FATAL' in l]
    print(a[0], 'rc', r.returncode, errs[:4]); return out
D = K / 'data' / 'levels' / 'test' / 'awash' / 'sky' / 'bitmaps'; D.mkdir(parents=True, exist_ok=True)
h2a_tex.colour(TEX / 'ca_forge_forge03_sky_diff_00_00.tga').resize((1024, 256), Image.LANCZOS).save(D / 'awash_sky.tif')
tool('bitmaps', wp(SKY, 'bitmaps'))
SH = wp(SKY, 'shaders') + B; P = 'Struct:render_method[0]/Block:parameters[%d]/'
bm = wp(SKY, 'bitmaps', 'awash_sky.bitmap')
te.edit([
    {'op': 'copy', 'from': wp(ZS, 'shaders', 'sundisk.shader'), 'to': SH + 'fw_forgemap03_sky.shader', 'overwrite': True},
    {'op': 'set', 'tag': SH + 'fw_forgemap03_sky.shader', 'field': P % 1 + 'bitmap', 'value': bm},
    {'op': 'set', 'tag': SH + 'fw_forgemap03_sky.shader', 'field': P % 2 + 'bitmap', 'value': bm},
    {'op': 'set', 'tag': SH + 'fw_forgemap03_sky.shader', 'field': 'Struct:render_method[0]/Block:options[7]/short', 'value': '0'},
    {'op': 'copy', 'from': wp(ZS, 'shaders', 'skydome.shader'), 'to': SH + 'ca_ravine_skybox_gradient.shader', 'overwrite': True},
    {'op': 'copy', 'from': wp('levels', 'test', 'awash', 'shaders', 'fw_forgemap03_clouds.shader'), 'to': SH + 'fw_forgemap03_clouds.shader', 'overwrite': True},
])
tool('render', SKY, 'final')
te.edit([
    {'op': 'copy', 'from': wp(ZS, 'sky.model'), 'to': wp(SKY, 'awash_sky.model'), 'overwrite': True},
    {'op': 'set', 'tag': wp(SKY, 'awash_sky.model'), 'field': 'render model', 'value': wp(SKY, 'sky.render_model')},
    {'op': 'copy', 'from': wp(ZS, 'sky.scenery'), 'to': wp(SKY, 'awash_sky.scenery'), 'overwrite': True},
    {'op': 'set', 'tag': wp(SKY, 'awash_sky.scenery'), 'field': 'Struct:object[0]/model', 'value': wp(SKY, 'awash_sky.model')},
    {'op': 'set', 'tag': wp('levels', 'test', 'awash', 'awash.scenario'), 'field': 'Block:skies[0]/sky', 'value': wp(SKY, 'awash_sky.scenery')},
])
# `tool render` writes the sky render model without sky lights (and `tool render-sky` generates none from these shaders):
# put the bake's sun and sky glow back every time (sky_lights.py); without them a bake has no sun or sky light at all
subprocess.run([sys.executable, str(Path(__file__).with_name('sky_lights.py'))], check=True)
print('sky done')
