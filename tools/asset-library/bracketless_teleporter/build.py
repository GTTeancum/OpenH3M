r"""Bracketless teleporters (user 2026-12-17): "I only want the brackets gone in gameplay. The bottom bracket should show
in Forge for orientation reasons." Official tools only (tool render, TagEdit/ManagedBlam copies of stock Halo 3 tags).

How it works (engine reading, .local/forge-tests/audit/editor-only.md): object creation (sub_8232F3D8) hides any object
whose definition's multiplayer block has "only visible in editor" when the session is not a Forge (sandbox) game, and
that test runs for model-variant child objects too. So each teleporter is one object whose model shows only the
plasma, and whose model variant attaches a child object at marker 'bracket' holding the stock receiver's base plate
and direction indicator, flagged "only visible in editor": shown while forging, hidden in a match.

Tags under objects\multi\bracketless_teleporter\:
  portal_sender / portal_receiver   .render_model (make_jms.py), .model (copy of the stock teleporter model)
  bracket                           .render_model, .model, .scenery (copy of stock respawn_point.scenery, type ordinary)
  bracketless_sender.crate / bracketless_receiver.crate / bracketless_2way.crate   copies of the three stock crates
  shaders\*.shader                  copies of the stock objects\multi\shaders the geometry uses
Usage: build.py   (run make_jms.py in Blender first)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); import kit
B = chr(92); wp = lambda *p: B.join(p)
R = wp('objects', 'multi', 'bracketless_teleporter'); W = kit.WORK / 'bracketless'; W.mkdir(parents=True, exist_ok=True)
def tool(*a, name):
    rc, out = kit.htool(*a, log=W / (name + '.log')); print(name, rc, out.strip().splitlines()[-1][-160:] if out.strip() else '')
    return rc, out
SH = wp('objects', 'multi', 'shaders')
ops = []
for part, shaders in (('portal_sender', ['green_plasma_sender.shader_halogram']), ('portal_receiver', ['green_plasma_receiver.shader_halogram']),
                      ('bracket', ['2way_teleporter.shader', 'indicator_illum.shader'])):
    for s in shaders:
        ops.append({'op': 'copy', 'from': wp(SH, s), 'to': wp(R, part, 'shaders', s), 'overwrite': True})
kit.edit(ops, 'bt-shaders')
for part in ('portal_sender', 'portal_receiver', 'bracket'):
    rc, out = tool('render', wp(R, part), 'draft', name='render-' + part)
    if not (kit.TAGS / R / part / (part + '.render_model')).exists(): raise SystemExit('render import failed: ' + part + out[-1500:])
STOCK = wp('objects', 'multi')
V = 'Block:variants[0]/'
def model(part, src, child):
    mo = wp(R, part, part + '.model')
    o = [{'op': 'copy', 'from': src, 'to': mo, 'overwrite': True},
         {'op': 'set', 'tag': mo, 'field': 'render model', 'value': wp(R, part, part + '.render_model')},
         {'op': 'set', 'tag': mo, 'field': 'collision model', 'value': ''},
         {'op': 'set', 'tag': mo, 'field': 'physics_model', 'value': ''},
         {'op': 'clear', 'tag': mo, 'block': 'variants'}]
    if child:
        o += [{'op': 'add', 'tag': mo, 'block': 'variants', 'count': 1},
              {'op': 'set', 'tag': mo, 'field': V + 'name', 'value': 'default'},
              {'op': 'add', 'tag': mo, 'block': V + 'regions', 'count': 1},
              {'op': 'set', 'tag': mo, 'field': V + 'Block:regions[0]/region name', 'value': 'default'},
              {'op': 'add', 'tag': mo, 'block': V + 'Block:regions[0]/permutations', 'count': 1},
              {'op': 'set', 'tag': mo, 'field': V + 'Block:regions[0]/Block:permutations[0]/permutation name', 'value': 'default'},
              {'op': 'set', 'tag': mo, 'field': V + 'Block:regions[0]/Block:permutations[0]/probability', 'value': '1'},
              {'op': 'add', 'tag': mo, 'block': V + 'objects', 'count': 1},
              {'op': 'set', 'tag': mo, 'field': V + 'Block:objects[0]/parent marker', 'value': 'bracket'},
              {'op': 'set', 'tag': mo, 'field': V + 'Block:objects[0]/child object', 'value': wp(R, 'bracket', 'bracket.scenery')}]
    return o
ops = model('portal_sender', wp(STOCK, 'teleporter_sender', 'teleporter_sender.model'), True)
ops += model('portal_receiver', wp(STOCK, 'teleporter_reciever', 'teleporter_reciever.model'), True)
ops += model('bracket', wp(STOCK, 'teleporter_reciever', 'teleporter_reciever.model'), False)
br = wp(R, 'bracket', 'bracket.scenery'); MP = 'Struct:object[0]/Block:multiplayer object[0]/'
ops += [{'op': 'copy', 'from': wp(STOCK, 'spawning', 'respawn_point.scenery'), 'to': br, 'overwrite': True},
        {'op': 'set', 'tag': br, 'field': 'Struct:object[0]/model', 'value': wp(R, 'bracket', 'bracket.model')},
        {'op': 'set', 'tag': br, 'field': 'Struct:object[0]/default model variant', 'value': ''},
        {'op': 'set', 'tag': br, 'field': MP + 'type', 'value': '0'},
        {'op': 'set', 'tag': br, 'field': MP + 'flags', 'value': 'only visible in editor|candy monitor should ignore'},
        {'op': 'set', 'tag': br, 'field': 'Struct:object[0]/bounding radius', 'value': '0.9'},
        {'op': 'set', 'tag': br, 'field': 'Struct:object[0]/bounding offset', 'value': '0,0,0'},
        {'op': 'set', 'tag': br, 'field': 'pathfinding policy', 'value': '2'},
        {'op': 'set', 'tag': br, 'field': 'lightmapping policy', 'value': '2'}]
for name, src, part in (('bracketless_sender', 'teleporter_sender', 'portal_sender'), ('bracketless_receiver', 'teleporter_reciever', 'portal_receiver'),
                        ('bracketless_2way', 'teleporter_2way', 'portal_sender')):
    cr = wp(R, name + '.crate')
    ops += [{'op': 'copy', 'from': wp(STOCK, src, src + '.crate'), 'to': cr, 'overwrite': True},
            {'op': 'set', 'tag': cr, 'field': 'Struct:object[0]/model', 'value': wp(R, part, part + '.model')},
            {'op': 'set', 'tag': cr, 'field': 'Struct:object[0]/default model variant', 'value': 'default'}]
kit.edit(ops, 'bt-objects')
for t in (wp(R, 'portal_sender', 'portal_sender.model'), br, wp(R, 'bracketless_sender.crate')): print(kit.dump(t))
