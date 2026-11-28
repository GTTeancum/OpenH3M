"""Reach Reflection's three lifts and its elevator -> Halo 3, through TagEdit (official ManagedBlam).

Shared Reach rule (REACH-CONVERSION-PROCESS.md, gravity lifts): start with the stock H3 equivalent; if its force or exit
direction does not suit the passage, Reach's values may be copied. Stock H3 permanent gravity lift tested 2026-11-27 at
Reach's west lift: it bobbed the player between body heights 244.2 and 245.9 and never delivered them to the 245.8
walkway (feet reached about 245.6), with or without steering toward it. So each Reach ivorytower_lift crate becomes the
Reach-valued `reflection_lift` crate (make_lift.py) at the same position and facing, and each Reach gravlift_air_duct
effect scenery becomes the stock Halo 3 lift effect (The Pit's airlift) at the same position.
Usage: reach_lifts_to_h3.py <reach scenario.xml> <h3 scenario tag path> [--dry-run]"""
import json, re, sys
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\tombstone\tagedit')
B = chr(92)
LIFT = B.join(['levels', 'test', 'reflection', 'objects', 'reflection_lift', 'reflection_lift.crate'])
ELEVATOR = B.join(['levels', 'test', 'reflection', 'objects', 'reflection_elevator', 'reflection_elevator.device_machine'])
EFFECT = B.join(['levels', 'multi', 'cyberdyne', 'fx', 'airlift', 'airlift.effect_scenery'])


def placements(xml, block, typ):
    s = xml.index('\n    <field name="%s" value=' % block); e = xml.find('\n    <field name=', s + 10); out = []
    for m in re.finditer(r'\n    <element index="\d+"[^>]*>(.*?)\n    </element>', xml[s:e], re.S):
        el = m.group(1)
        if re.search(r'name="type" value="%s"' % typ, el):
            pos = re.search(r'name="position" value="([^"]*)"', el).group(1)
            yaw = float(re.search(r'name="rotation" value="([^"]*)"', el).group(1).split(',')[0])
            out.append((pos, yaw))
    return out


def place(T, block, palette_tag, items, otype, uid0):
    pal = {'crates': 'crate palette', 'machines': 'machine palette'}.get(block, block + ' palette')
    ops = [{'op': 'clear', 'tag': T, 'block': 'Block:%s' % block}, {'op': 'clear', 'tag': T, 'block': 'Block:' + pal},
           {'op': 'add', 'tag': T, 'block': 'Block:' + pal, 'count': 1},
           {'op': 'set', 'tag': T, 'field': 'Block:%s[0]/name' % pal, 'value': palette_tag}]
    for i, (pos, yaw) in enumerate(items):
        b = 'Block:%s[%d]/' % (block, i); o = b + 'Struct:object data[0]/'
        ops += [{'op': 'add', 'tag': T, 'block': 'Block:%s' % block, 'count': 1},
                {'op': 'set', 'tag': T, 'field': b + 'type', 'value': '0'},
                {'op': 'set', 'tag': T, 'field': o + 'position', 'value': pos},
                {'op': 'set', 'tag': T, 'field': o + 'rotation', 'value': '%.4f,0,0' % yaw},
                {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/unique id', 'value': str(uid0 + i)},
                {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/origin bsp index', 'value': '0'},
                {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/type', 'value': otype},
                {'op': 'set', 'tag': T, 'field': o + 'Struct:object id[0]/source', 'value': 'editor'}]
    return ops


def main():
    xml = open(sys.argv[1], encoding='utf-8', errors='replace').read(); T = sys.argv[2]
    lifts = placements(xml, 'crates', 'ivorytower_lift'); fx = placements(xml, 'effect scenery', 'gravlift_air_duct')
    ops = [{'op': 'clear', 'tag': T, 'block': 'Block:equipment'}, {'op': 'clear', 'tag': T, 'block': 'Block:equipment palette'}]
    ops += place(T, 'crates', LIFT, lifts, 'crate', 6000) + place(T, 'effect scenery', EFFECT, fx, 'effect_scenery', 6100)
    # Reach's elevator (ivory_tower_elevator gear machine) -> its Halo 3 build (export_elevator.py), same placement
    elevators = placements(xml, 'machines', 'ivory_tower_elevator')
    ops += place(T, 'machines', ELEVATOR, elevators, 'machine', 6200)
    print(json.dumps(dict(lifts=lifts, effects=fx, elevators=elevators)))
    if '--dry-run' in sys.argv: return
    import te
    print(te.edit(ops)[-200:])


main()
