"""Give converted Forge pieces their own render bounding sphere in the model tag's "model object data" (2026-12-11).

make_pieces.py copies each piece's .model from stock Sandbox's sand_block_flat, and with it sand_block_flat's model object
data (offset, radius 0.752). Halo 3's tool derives an object's fade-out from that radius when the model's own disappear
distance is 0 (stock: begin fade 60 x radius, disappear 80 x radius; the built Impacted map holds 45.13 / 60.17 for every
converted piece), so every converted piece vanished 60 units from the camera, the 300-unit asteroids included. Stock
Sandbox pieces carry their own radius there; this sets each piece's from its render model's position bounds (centre of
the bounds, half the diagonal), so the tool's fade-out follows the piece's size as for stock objects.
Usage: fix_model_radius.py <tag folder> [...]   e.g. levels\\test\\impact\\objects levels\\test\\awash\\objects
       (every <folder>\\<name>\\<name>.model with a <name>.render_model beside it)"""
import os, sys
from pathlib import Path
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\tombstone\tagedit')
import te
B = chr(92)
TAGS = Path(r'C:\Programming\GitHub\OpenH3M\.local\h3ek-source\tags')
TEMP = Path(r'C:\Programming\GitHub\OpenH3M\.local\impact\temp\model-radius')


def sphere(dump_text):
    pb = {}
    for line in dump_text.splitlines():
        if 'compression info[0]/position bounds ' in line:
            pb[line.split('\t')[0][-1]] = [float(v) for v in line.split('\t')[2].split(',')]
    if len(pb) != 2: return None
    (x0, x1, y0), (y1, z0, z1) = pb['0'], pb['1']
    centre = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    return centre, ((x1 - x0) ** 2 + (y1 - y0) ** 2 + (z1 - z0) ** 2) ** 0.5 / 2


def ops_for(folder, n, dump_text):
    s = sphere(dump_text)
    if not s: return None, None
    (cx, cy, cz), r = s
    mo = B.join((folder, n, n + '.model'))
    return [{'op': 'set', 'tag': mo, 'field': 'Block:model object data[0]/offset', 'value': '%.4f,%.4f,%.4f' % (cx, cy, cz)},
            {'op': 'set', 'tag': mo, 'field': 'Block:model object data[0]/radius', 'value': '%.4f' % r}], r


if __name__ == '__main__':
    TEMP.mkdir(parents=True, exist_ok=True)
    pieces = []
    for folder in sys.argv[1:]:
        root = TAGS / folder.replace(B, '/')
        for n in sorted(os.listdir(root)):
            if (root / n / (n + '.model')).exists() and (root / n / (n + '.render_model')).exists():
                pieces.append((folder, n))
    dumps = [{'op': 'dump', 'tag': B.join((f, n, n + '.render_model')), 'out': str(TEMP / ('%d.txt' % k))} for k, (f, n) in enumerate(pieces)]
    for i in range(0, len(dumps), 50): te.edit(dumps[i:i + 50], timeout=1800)
    sets, done = [], []
    for k, (f, n) in enumerate(pieces):
        ops, r = ops_for(f, n, (TEMP / ('%d.txt' % k)).read_text(encoding='utf-8'))
        (TEMP / ('%d.txt' % k)).unlink()
        if ops: sets += ops; done.append((n, round(r, 2)))
        else: print('no render bounds, left as is:', n)
    for i in range(0, len(sets), 200): te.edit(sets[i:i + 200], timeout=1800)
    TEMP.rmdir()
    print(len(done), 'models:', ', '.join('%s %.2f' % x for x in done))
