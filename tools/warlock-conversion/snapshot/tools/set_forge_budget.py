"""Set the Forge budget, and optionally the price of named Forge menu items, of a finished 360 Halo 3 map.

Written 2026-12-11 (user: "If you need to up budgets, do so. People may want to make modifications of baked in Forge
variants"). The game takes a saved layout's budget from the map's scenario ("sandbox budget", scnr +0x10), not from
the layout file (checked: a Cyanic file claiming 15,000 still showed Installation 08's 10,000), so more room for edits
means a higher map budget. Nothing else in the map changes and the file keeps its size (MapBuilder with no reserve,
header digests refreshed as fix_piece_physics.py does). Saved layouts must then be reconverted against the new map
(their header carries the budget and every quota carries its menu price; h3_saved_layout.native_quotas checks prices).

Items are found through the scenario's Forge palettes by tag name or, for unnamed tags, by the menu label, or by
--names (a map_palette.py manifest whose rows give the names; Awash's converted pieces are unnamed with display labels).
--maximum (2026-12-12, Cyanic on Awash: Awash allowed 8 of each piece) sets the menu limit of the items matching a
name pattern (fnmatch); limits stay within 0..255, the most a saved layout's one-byte quota field holds.
Usage: set_forge_budget.py <map> <output map> --budget 5000 --xex <default.xex> [--price name=2000,...]
       [--maximum 'fi_*=64',...] [--names <palette json>] [--report <json>]
"""
import argparse
import fnmatch
import json
import struct
from pathlib import Path

from build_scenario_checkpoint import resource_salt
from map_builder import MapBuilder
from string_ids import StringTable

BUDGET = 0x10          # scnr: sandbox budget (real), as map_palette.py reads it
PALETTES = 0x1e8       # scnr: seven Forge palettes, 12-byte block references
ROW, PRICE = 48, 24    # palette row size; price (real)
MAXIMUM = 20           # palette row: maximum allowed (int32), as map_palette.py reads it


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('map', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--budget', type=float, required=True)
    p.add_argument('--price', default='')
    p.add_argument('--maximum', default='')
    p.add_argument('--names', type=Path)
    p.add_argument('--xex', type=Path, required=True)
    p.add_argument('--report', type=Path)
    a = p.parse_args()
    prices = {}
    for item in filter(None, (x.strip() for x in a.price.split(','))):
        name, value = item.split('=')
        prices[name.strip()] = float(value)
    if not 0 < a.budget < 1e6 or any(not 0 <= v <= a.budget for v in prices.values()):
        raise ValueError('Budget or price out of range')
    maxima = []
    for item in filter(None, (x.strip() for x in a.maximum.split(','))):
        pattern, value = item.split('=')
        if not 0 <= int(value) <= 255: raise ValueError('Maximum outside 0..255')
        maxima.append((pattern.strip(), int(value)))
    named = {}
    if a.names:
        for e in json.loads(a.names.read_text())['palette']:
            if e.get('name'): named[(e['kind'], e['index'], e['datum'])] = e['name'].split('\\')[-1]
    salt = resource_salt(a.xex)
    b = MapBuilder(str(a.map), 0)
    c = b.cache
    try:
        def address(offset, size, expected):
            at = c.base + (offset - c.start)
            if b.read(at, size) != expected:
                raise ValueError('Address mapping check failed')
            return at
        st = StringTable(c)
        root = next(t['offset'] for t in c.tags.values() if t['group'] == 'scnr')
        old_budget = c.unpack('f', root + BUDGET)[0]
        b.put(address(root + BUDGET, 4, struct.pack('>f', old_budget)), 'f', a.budget)
        changes, found = [], set()
        for kind in range(1, 8):
            for index, row in enumerate(c.block(root + PALETTES + (kind - 1) * 12, ROW)):
                datum = c.u(row + 12)
                if datum == 0xFFFFFFFF:
                    continue
                name = (c.name(datum & 65535) or '').split('\\')[-1] or named.get((kind, index, datum)) or \
                    (st.text(c.u(row + 16)) or '')
                limit = next((v for pat, v in maxima if fnmatch.fnmatchcase(name, pat)), None)
                if limit is not None:
                    old = c.unpack('i', row + MAXIMUM)[0]
                    b.put(address(row + MAXIMUM, 4, struct.pack('>i', old)), 'i', limit)
                    changes.append(dict(item=name, kind=kind, index=index, maximum_before=old, maximum_after=limit))
                if name in prices:
                    old = c.unpack('f', row + PRICE)[0]
                    b.put(address(row + PRICE, 4, struct.pack('>f', old)), 'f', prices[name])
                    changes.append(dict(item=name, kind=kind, index=index, price_before=old, price_after=prices[name]))
                    found.add(name)
        if set(prices) - found:
            raise ValueError('Not in the Forge palettes: ' + ', '.join(sorted(set(prices) - found)))
        payload = b.finish(salt)
    finally:
        b.close()
    if len(payload) != a.map.stat().st_size:
        raise ValueError('Map size changed')
    a.output.write_bytes(payload)
    report = dict(map=str(a.map), output=str(a.output), bytes=len(payload), budget_before=old_budget,
                  budget_after=a.budget, prices=changes)
    if a.report:
        a.report.write_text(json.dumps(report, indent=1))
    print('budget', old_budget, '->', a.budget, '; prices', [(x['item'], x['price_before'], x['price_after']) for x in changes if 'price_after' in x],
          '; maxima set', sum(1 for x in changes if 'maximum_after' in x))


if __name__ == '__main__':
    main()
