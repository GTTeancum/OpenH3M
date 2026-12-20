"""Forge palette manifest of a finished 360 Halo 3 map (read only), in the form convert_reach_layout.py's --assets takes:
{sha256, palette: [{kind, index, datum, name, group, display_sid, maximum, price}]}. Unnamed tags take their menu
label as the object name when it is a Forge World piece name (ff_*). Reads the scenario's seven map variant
palettes (vehicles, weapons, equipment, scenery, teleporters, goals, spawners) as stage_forge_layout_assets.py does.
Usage: map_palette.py <map> <output json inside the repository>"""
import hashlib, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/warlock-conversion/snapshot/tools'))
from cache_reader import Cache
from string_ids import StringTable

def manifest(path):
    c = Cache(path)
    try:
        root = next(t['offset'] for t in c.tags.values() if t['group'] == 'scnr')
        st = StringTable(c); result = []
        for kind in range(1, 8):
            for index, row in enumerate(c.block(root + 0x1e8 + (kind - 1) * 12, 48)):
                datum = c.u(row + 12)
                if datum == 0xFFFFFFFF: continue
                name = c.name(datum & 65535)
                # unnamed tags (Forge Gulch's Forge World pieces): the menu label is the object's own name (ff_bank_1x1)
                if not name:
                    label = st.text(c.u(row + 16))
                    if label and label.startswith('ff_'): name = 'objects\\levels\\forge\\%s\\%s' % (label, label)
                result.append(dict(kind=kind, index=index, datum=datum, name=name,
                                   group=c.tags[datum & 65535]['group'], display_sid=c.u(row + 16),
                                   maximum=c.unpack('i', row + 20)[0], price=c.unpack('f', row + 24)[0]))
        return dict(map=str(path), sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(),
                    map_id=c.u(root + 8), budget=c.unpack('f', root + 16)[0], palette=result)
    finally:
        c.close()

if __name__ == '__main__':
    out = Path(sys.argv[2]).resolve()
    if not out.is_relative_to(ROOT): raise ValueError('Output must stay inside the repository')
    m = manifest(sys.argv[1]); out.write_text(json.dumps(m, indent=1))
    print(len(m['palette']), 'entries; map id', m['map_id'], 'budget', m['budget'])
