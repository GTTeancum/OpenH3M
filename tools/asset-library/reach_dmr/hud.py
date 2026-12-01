r"""Reach DMR HUD (user 2026-11-30: "The DMR icon is the bigger win"): the stock Battle Rifle HUD with its two weapon
picture widgets (artist name "scematic", collections 4 and 5) pointed at a DMR icon drawn in the Halo 3 HUD style
(.local\headlong\weapons\icon\make_dmr_icon.py). The icon bitmap is a CHUD bitmap with one sequence / one sprite
placed like the Battle Rifle's sprite in weapon_scematics. Official tools: tool bitmap_single, patch-tag-field, and
ManagedBlam (TagEdit). Usage: hud.py"""
import shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); import kit
B = chr(92); wp = lambda *p: B.join(p)
R = wp('objects', 'weapons', 'rifle', 'reach_dmr')
W = kit.WORK / 'reach_dmr'
ICON = Path(r'C:\Programming\GitHub\OpenH3M\.local\headlong\weapons\icon\dmr_icon_sheet.tif')
data = kit.DATA / R / 'bitmaps'; data.mkdir(parents=True, exist_ok=True)
shutil.copyfile(ICON, data / 'reach_dmr_hud.tif')
tag = wp(R, 'bitmaps', 'reach_dmr_hud.bitmap')
rc, out = kit.htool('bitmap_single', str(Path(R) / 'bitmaps' / 'reach_dmr_hud.tif'), log=W / 'hud-import.log'); print('import', rc, out.strip()[-200:])
rc, out = kit.htool('patch-tag-field', tag, 'bitmap_block_struct[0].Usage', 'CHUD related bitmap', log=W / 'hud-patch.log'); print('patch', rc, out.strip()[-200:])
rc, out = kit.htool('bitmap_single', str(Path(R) / 'bitmaps' / 'reach_dmr_hud.tif'), log=W / 'hud-reimport.log'); print('reimport', rc, out.strip()[-200:])
# one sequence, one sprite: 116 x 37 (the 360 Battle Rifle sprite's size) at the top-left of the 128 x 64 sheet,
# registration at its centre (as the 360 BR's)
S = 'Block:sequences[0]/'
ops = [{'op': 'clear', 'tag': tag, 'block': 'Block:sequences'}, {'op': 'add', 'tag': tag, 'block': 'Block:sequences'},
       {'op': 'set', 'tag': tag, 'field': S + 'name', 'value': 'dmr'}, {'op': 'set', 'tag': tag, 'field': S + 'bitmap count', 'value': '1'},
       {'op': 'add', 'tag': tag, 'block': S + 'Block:sprites'}]
for f, v in (('left', 0), ('right', 116 / 128), ('top', 0), ('bottom', 37 / 64)):
    ops.append({'op': 'set', 'tag': tag, 'field': S + 'Block:sprites[0]/' + f, 'value': repr(v)})
ops.append({'op': 'set', 'tag': tag, 'field': S + 'Block:sprites[0]/registration point', 'value': '%r,%r' % (58 / 128, 18.5 / 64)})
BR = wp('ui', 'chud', 'battle_rifle.chud_definition'); HUD = wp('ui', 'chud', 'reach_dmr.chud_definition')
ops.append({'op': 'copy', 'from': BR, 'to': HUD, 'overwrite': True})
for c, w in ((4, 0), (5, 1)):
    b = 'Block:widget collections[%d]/Block:bitmap widgets[%d]/' % (c, w)
    ops += [{'op': 'set', 'tag': HUD, 'field': b + 'bitmap', 'value': tag}, {'op': 'set', 'tag': HUD, 'field': b + 'sequence index', 'value': '0'}]
ops.append({'op': 'set', 'tag': wp(R, 'reach_dmr.weapon'), 'field': 'Struct:player interface[0]/chud interface', 'value': HUD})
print(kit.edit(ops, 'dmr_hud')[-60:])
print(kit.dump(tag)); print(kit.dump(HUD))
