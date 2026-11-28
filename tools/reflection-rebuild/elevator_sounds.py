"""Reach's elevator sounds on the Halo 3 elevator (user 2026-11-28: "the proper elevator").

Reach plays them from the elevator's frame event list (HREK ivory_tower_elevator.frame_event_list, exported to
C:\\Programming\\GitHub\\OpenH3M\\.local\\reflection-hrek\\elevator.frame_event_list.xml): 5 sounds, 20 sound events on the
'position' animation, each at a frame offset on one of the model's four audio markers. Halo 3 keeps the same thing in the
animation graph itself (sound references + per-animation sound events), so they are written there through TagEdit.
The sound tags in the H3 kit are stand-ins (a copy of a stock H3 device sound under Reach's names): the port to the 360
map takes the real sound data from the Reach 360 map by name (Inject360 --sound-donor), XMA copied unchanged.
Usage: elevator_sounds.py [--dry-run]"""
import re, shutil, sys
from pathlib import Path
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\tombstone\tagedit')
B = chr(92)
KIT = Path(r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source\tags')
XML = Path(r'C:\Programming\GitHub\OpenH3M\.local\reflection-hrek\elevator.frame_event_list.xml')
JMAD = B.join(['levels', 'test', 'reflection', 'objects', 'reflection_elevator', 'reflection_elevator.model_animation_graph'])
SOUND_DIR = B.join(['sound', 'device_machines', 'omaha', 'doors_lifts', 'ivory_tower_elevator'])
STAND_IN = KIT / 'sound' / 'device_machines' / 'a50_door' / 'open.sound'


def read_events():
    x = XML.read_text(encoding='utf-8', errors='replace')
    sounds = re.findall(r'<field name="sound" value="([^"]*)" type="tag reference"/>', x)
    events = re.findall(r'name="sound" value="([^"]*)" type="short block index"/>\s*<field name="frame offset" value="(\d+)"'
                        r' type="short integer"/>\s*<field name="marker name" value="([^"]*)"', x)
    return sounds, [(sounds.index(s), int(f), m) for s, f, m in events]


def main():
    sounds, events = read_events()
    print(len(sounds), 'sounds', sounds, len(events), 'events')
    if '--dry-run' in sys.argv: print(events); return
    d = KIT / SOUND_DIR.replace(B, '/'); d.mkdir(parents=True, exist_ok=True)
    for s in sounds:
        t = d / (s + '.sound')
        if not t.exists(): shutil.copy2(STAND_IN, t)
    T = JMAD; R = 'Struct:definitions[0]/'
    ops = [{'op': 'clear', 'tag': T, 'block': R + 'Block:sound references'},
           {'op': 'clear', 'tag': T, 'block': R + 'Block:animations[0]/Block:sound events'}]
    for i, s in enumerate(sounds):
        ops += [{'op': 'add', 'tag': T, 'block': R + 'Block:sound references', 'count': 1},
                {'op': 'set', 'tag': T, 'field': R + 'Block:sound references[%d]/sound' % i, 'value': SOUND_DIR + B + s + '.sound'}]
    for i, (si, f, m) in enumerate(events):
        b = R + 'Block:animations[0]/Block:sound events[%d]/' % i
        ops += [{'op': 'add', 'tag': T, 'block': R + 'Block:animations[0]/Block:sound events', 'count': 1},
                {'op': 'set', 'tag': T, 'field': b + 'sound', 'value': str(si)},
                {'op': 'set', 'tag': T, 'field': b + 'frame', 'value': str(f)},
                {'op': 'set', 'tag': T, 'field': b + 'marker name', 'value': m}]
    import te
    print(te.edit(ops)[-300:])


main()
