r"""Destiny Awaits poster Forge object (user 2026-12-01: ODST's poster as a placeable Forge object, later baked into the map
at the user's own placement). Official tools only: tool bitmap_single / patch-tag-field / render / collision, and
TagEdit (ManagedBlam) copies of stock Halo 3 tags:
  textures   extract.py (original ODST disc poster_asklon + its CTX1 normal map) -> bitmaps\destiny_poster(_bump)
  material   copy of stock objects\gear\human\industrial\shaders\box_labels.shader (base map + bump map) on the poster
  geometry   make_jms.py (Blender, General-101 JMS exporter): 0.6 x 0.3 unit panel, 3 cm thick, collision box
  model      (made before the render import, which reads its PRT settings) copy of stock objects\levels\dlc\bunkerworld\door_sign\door_sign.model (Standoff's door sign)
  crate      copy of stock Sandbox objects\levels\dlc\sandbox\sand_block_flat\sand_block_flat.crate (a Forge piece that
             stays where it is placed; every stock Forge scenery row is a crate) pointing at the poster model
Usage: build.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); import kit
B = chr(92); wp = lambda *p: B.join(p)
R = wp('objects', 'scenery', 'destiny_poster'); W = kit.WORK / 'destiny_poster'; W.mkdir(parents=True, exist_ok=True)
def tool(*a, name):
    rc, out = kit.htool(*a, log=W / (name + '.log')); print(name, rc, out.strip().splitlines()[-1][-160:] if out.strip() else '')
    return rc, out
bm = wp(R, 'bitmaps', 'destiny_poster.bitmap'); bump = wp(R, 'bitmaps', 'destiny_poster_bump.bitmap')
tool('bitmap_single', wp(R, 'bitmaps', 'destiny_poster.tif'), name='bitmap')
tool('bitmap_single', wp(R, 'bitmaps', 'destiny_poster_bump.tif'), name='bump1')
tool('patch-tag-field', bump, 'bitmap_block_struct[0].Usage', 'ZBrush Bump Map (from Bump Map)', name='bump-usage')
tool('bitmap_single', wp(R, 'bitmaps', 'destiny_poster_bump.tif'), name='bump2')
sh = wp(R, 'shaders', 'destiny_poster.shader')
P = 'Struct:render_method[0]/Block:parameters[%d]/bitmap'
kit.edit([{'op': 'copy', 'from': wp('objects', 'gear', 'human', 'industrial', 'shaders', 'box_metal_corners.shader'), 'to': wp(R, 'shaders', 'destiny_poster_frame.shader'), 'overwrite': True},
          {'op': 'copy', 'from': wp('objects', 'gear', 'human', 'industrial', 'shaders', 'box_labels.shader'), 'to': sh, 'overwrite': True},
          {'op': 'set', 'tag': sh, 'field': P % 0, 'value': bm}, {'op': 'set', 'tag': sh, 'field': P % 1, 'value': bump}], 'poster-shader')
DS = wp('objects', 'levels', 'dlc', 'bunkerworld', 'door_sign', 'door_sign')
mo, sc = wp(R, 'destiny_poster.model'), wp(R, 'destiny_poster.scenery')
SB = wp('objects', 'levels', 'dlc', 'sandbox', 'sand_block_flat', 'sand_block_flat')
kit.edit([{'op': 'copy', 'from': DS + '.model', 'to': mo, 'overwrite': True},
          {'op': 'set', 'tag': mo, 'field': 'render model', 'value': wp(R, 'destiny_poster.render_model')},
          {'op': 'set', 'tag': mo, 'field': 'collision model', 'value': wp(R, 'destiny_poster.collision_model')},
          {'op': 'set', 'tag': mo, 'field': 'physics_model', 'value': wp(R, 'destiny_poster.physics_model')},
          {'op': 'set', 'tag': mo, 'field': 'Block:model object data[0]/offset', 'value': '0.005,0,0'},
          {'op': 'set', 'tag': mo, 'field': 'Block:model object data[0]/radius', 'value': '0.34'},
          {'op': 'copy', 'from': DS + '.scenery', 'to': sc, 'overwrite': True},
          {'op': 'set', 'tag': sc, 'field': 'lightmapping policy', 'value': 'Dynamic'},
          {'op': 'set', 'tag': sc, 'field': 'Struct:object[0]/model', 'value': mo}], 'poster-object')
rc, out = tool('render', R, 'draft', name='render')
rc2, out2 = tool('collision', R, name='collision')
rc3, out3 = tool('physics', R, name='physics')
# like Sandbox's pieces (sand_block_flat.physics_model): fixed motion (stays exactly where it is placed, mid-air
# included) and a real global material name (the model's collision material flat_metal maps to hard_metal_thick)
ph = wp(R, 'destiny_poster.physics_model')
kit.edit([{'op': 'set', 'tag': ph, 'field': 'Block:rigid bodies[0]/motion type', 'value': '5'},
          {'op': 'set', 'tag': ph, 'field': 'Block:materials[0]/name', 'value': 'hard_metal_thick'}], 'poster-physics')
if not (kit.TAGS / (R + B + 'destiny_poster.render_model')).exists() or not (kit.TAGS / (R + B + 'destiny_poster.collision_model')).exists():
    raise SystemExit('render/collision import failed:\n' + out[-1500:] + out2[-1500:])
for t in (mo, sc): print(kit.dump(t))
