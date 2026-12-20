"""Make named Forge pieces of a finished 360 Halo 3 map stay where they are placed (physics motion type Fixed).

Written 2026-12-11 for Chateau on Forge Gulch. Reach lets each placed object carry its own physics setting (Normal,
Fixed, Phased); a Halo 3 saved layout has no such field, so a piece keeps whatever its own physics model says.
Forge Gulch's pieces come from Ryno's MCC Forge World port, where every piece's rigid bodies are Fixed except
ff_walkway_small_cover and ff_arena_window (Box: they fall and tumble). Chateau places 40 walkways and 4 windows
off the ground, all set to stay in place in Reach (placement physics bits 3), so in Halo 3 they dropped onto the
braces and slopes at load. This sets every rigid body of the named pieces' physics models to Fixed (5), as stock
Halo 3 Forge structure pieces are (sandbox.map: 44 of 48 Forge physics models Fixed). Nothing else in the map changes;
the file keeps its size (MapBuilder with no reserve, header digests refreshed by finalize_cache).

Pieces are found through the scenario's Forge palettes, by tag name or, for unnamed tags, by the menu label (Forge
Gulch's pieces are unnamed and labelled with their ff_ name), then object -> model (hlmt) -> physics model (phmo).
Usage: fix_piece_physics.py <map> <output map> --pieces ff_walkway_small_cover,ff_arena_window --xex <default.xex>
       [--report <json>]
"""
import argparse
import json
import struct
from pathlib import Path

from build_scenario_checkpoint import resource_salt
from map_builder import MapBuilder
from string_ids import StringTable

FIXED = 5
OBJECT_MODEL = 0x34          # object: Model tag reference (bloc.xml / obje)
MODEL_PHYSICS = 0x30         # hlmt: Physics Model tag reference
RIGID_BODIES, RIGID_STRIDE, MOTION_TYPE = 0x58, 0xB0, 0x1A   # phmo (phmo.xml)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('map', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--pieces', required=True)
    p.add_argument('--xex', type=Path, required=True)
    p.add_argument('--report', type=Path)
    a = p.parse_args()
    wanted = {x.strip() for x in a.pieces.split(',') if x.strip()}
    salt = resource_salt(a.xex)
    b = MapBuilder(str(a.map), 0)
    c = b.cache
    try:
        st = StringTable(c)
        root = next(t['offset'] for t in c.tags.values() if t['group'] == 'scnr')
        objects = {}
        for kind in range(1, 8):
            for row in c.block(root + 0x1e8 + (kind - 1) * 12, 48):
                datum = c.u(row + 12)
                if datum == 0xFFFFFFFF:
                    continue
                name = (c.name(datum & 65535) or '').split('\\')[-1] or (st.text(c.u(row + 16)) or '')
                if name in wanted:
                    objects.setdefault(name, set()).add(datum & 65535)
        missing = wanted - set(objects)
        if missing:
            raise ValueError('Not in the Forge palettes: ' + ', '.join(sorted(missing)))
        changes = []
        for name, indices in sorted(objects.items()):
            for index in sorted(indices):
                obj = c.tags[index]
                hlmt = c.u(obj['offset'] + OBJECT_MODEL + 12)
                if hlmt == 0xFFFFFFFF or c.tags[hlmt & 65535]['group'] != 'hlmt':
                    raise ValueError(f'{name}: no model')
                phmo = c.u(c.tags[hlmt & 65535]['offset'] + MODEL_PHYSICS + 12)
                if phmo == 0xFFFFFFFF or c.tags[phmo & 65535]['group'] != 'phmo':
                    raise ValueError(f'{name}: no physics model')
                rows = list(c.block(c.tags[phmo & 65535]['offset'] + RIGID_BODIES, RIGID_STRIDE))
                if not rows:
                    raise ValueError(f'{name}: physics model has no rigid bodies')
                before = []
                for row in rows:
                    old = c.unpack('H', row + MOTION_TYPE)[0]
                    if old > FIXED:
                        raise ValueError(f'{name}: unexpected motion type {old}')
                    before.append(old)
                    address = c.base + (row - c.start)
                    if b.read(address + MOTION_TYPE, 2) != struct.pack('>H', old):
                        raise ValueError('Address mapping check failed')
                    b.put(address + MOTION_TYPE, 'H', FIXED)
                changes.append(dict(piece=name, object=hex(index), physics_model=hex(phmo), motion_types_before=before,
                                    motion_type_after=FIXED))
        payload = b.finish(salt)
    finally:
        b.close()
    if len(payload) != a.map.stat().st_size:
        raise ValueError('Map size changed')
    a.output.write_bytes(payload)
    report = dict(map=str(a.map), output=str(a.output), bytes=len(payload), changes=changes)
    if a.report:
        a.report.write_text(json.dumps(report, indent=1))
    for ch in changes:
        print(ch['piece'], ch['physics_model'], ch['motion_types_before'], '->', FIXED)


if __name__ == '__main__':
    main()
