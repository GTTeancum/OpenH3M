"""Rewrite an already converted Halo 3 saved layout with the game's own quota table, against the current base map.

Written 2026-12-11. Layouts converted before that day (Hemorrhage, Asylum, Pinnacle, Paradiso, The Cage, 2026-10-23)
hold only the quotas of items in use, in the converter's order; the game reads quotas by menu position, so the budget
jumped on the first edit (FORGE-VARIANTS.md, "Quota table order and re-saving"). This takes the layout as its
converter report recorded it (report['layout']: objects, quotas, header values), rebuilds the table with
h3_saved_layout.native_quotas against --map (refusing items not on its menu, price differences and counts over a
row's limit) and writes it again. Placements, name, unique ID and signature are kept; the signature hash must match the
map; the maximum budget becomes the map's. --expect <bin> checks the report still describes that file byte for byte.
Usage: refresh_saved_layout.py --report <converter json> --map <base map> --output <bin> [--expect <old bin>]
       [--json <new report>]
"""
import argparse
import hashlib
import json
import zlib
from pathlib import Path

from cache_reader import Cache
from h3_saved_layout import native_quotas, write


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--report', type=Path, required=True)
    p.add_argument('--map', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--expect', type=Path)
    p.add_argument('--json', type=Path)
    a = p.parse_args()
    report = json.loads(a.report.read_text())
    layout = report['layout']
    if a.expect is not None:
        old = a.expect.read_bytes()
        if write(layout) != old:
            raise ValueError('The report does not reproduce ' + str(a.expect))
    data = a.map.read_bytes()
    if (~zlib.crc32(data[0x36c:0x46c]) & 0xffffffff) != layout['signature_hash']:
        raise ValueError('Layout signature hash does not match the map')
    c = Cache(a.map)
    try:
        root = next(t['offset'] for t in c.tags.values() if t['group'] == 'scnr')
        if c.u(root + 8) != layout['map_id']:
            raise ValueError('Map ID differs')
        layout['quotas'], layout['objects'] = native_quotas(c, root, layout['quotas'], layout['objects'])
        layout['maximum_budget'] = c.unpack('f', root + 16)[0]
    finally:
        c.close()
    layout['spent_budget'] = float(sum(q['count'] * q['price'] for q in layout['quotas']))
    if layout['spent_budget'] > layout['maximum_budget']:
        raise ValueError('Layout exceeds the map budget')
    out = write(layout)
    a.output.write_bytes(out)
    if a.json:
        new = dict(report, map_sha256=hashlib.sha256(data).hexdigest(), bytes=len(out),
                   sha256=hashlib.sha256(out).hexdigest(), layout=layout,
                   notes=report.get('notes', []) + ['Quota table rewritten by refresh_saved_layout.py (2026-12-11).'])
        a.json.write_text(json.dumps(new, indent=1))
    print('%s: %d placements, %.0f/%.0f budget, %d quotas' % (layout['name'], len(layout['objects']),
          layout['spent_budget'], layout['maximum_budget'], len(layout['quotas'])))


if __name__ == '__main__':
    main()
