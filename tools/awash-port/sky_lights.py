"""PROTOTYPE sky lights for Awash's sky render model: a stock map's sky-light list (sun + sky glow) and default lightprobe
copied unchanged
(Halo 3 bakes a level's sun and sky light from its sky render model's 'sky lights' block). Default Last Resort (zanzibar);
2026-12-02 test: riverworld (Valhalla: sun 45 degrees up from the opposite side, sky glow about equal to the sun, against
Last Resort's 40 degrees and about a third). Awash's own sun (H2A marker ca_warhouse_sun on its sky model, and the
sun-flare effect) is not translated yet. Usage: sky_lights.py [stock map folder]"""
import re, sys
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\tombstone\tagedit')
import te
B = chr(92)
MAP = sys.argv[1] if len(sys.argv) > 1 else 'zanzibar'
SRC = B.join(['levels', 'multi', MAP, 'sky', 'sky.render_model'])
TAG = B.join(['levels', 'test', 'awash', 'sky', 'sky.render_model'])
DUMP = B.join(['C:', 'Programming', 'GitHub', 'OpenH3M', '.local', 'awash', 'xml', MAP + '_sky_rm.txt'])
te.edit([{'op': 'dump', 'tag': SRC, 'out': DUMP}])
lights, probe = {}, {}
for line in open(DUMP, encoding='utf-8').read().split('\n'):
    m = re.match(r'Block:sky lights\[(\d+)\]/(direction|intensity|solid angle)\t\w+\t(.*)', line)
    if m: lights.setdefault(int(m.group(1)), {})[m.group(2)] = m.group(3)
    m = re.match(r'(Array:default lightprobe [rgb]\[\d+\]/coefficient)\t\w+\t(.*)', line)
    if m: probe[m.group(1)] = m.group(2)
ops = [{'op': 'clear', 'tag': TAG, 'block': 'Block:sky lights'}, {'op': 'add', 'tag': TAG, 'block': 'Block:sky lights', 'count': len(lights)}]
for i in sorted(lights):
    for k, v in lights[i].items():
        ops.append({'op': 'set', 'tag': TAG, 'field': f'Block:sky lights[{i}]/{k}', 'value': v})
# The render model's default lightprobe (spherical-harmonic light, 16 coefficients per colour) sits beside the sky lights
# and is part of the same authored sky lighting. `tool render` writes a generic placeholder into every render model
# (0.895, -1.085, 0, -1.085, 1.681, 0, -0.971: stronger directional than ambient, so one side lit and the rest black);
# stock skies carry a real one. Copied with the lights (2026-12-02, object lighting investigation; README).
ops += [{'op': 'set', 'tag': TAG, 'field': f, 'value': v} for f, v in probe.items()]
te.edit(ops)
print('sky lights copied:', len(lights), 'and default lightprobe:', len(probe), 'coefficients, from', MAP)
