"""Add named stock Halo 3 tags (with their native dependencies) from the original disc maps to a finished native map.

Written 2026-12-12 for Forge Cove: stage_forge_layout_assets.py builds every imported Reach Forge World material on a
stock opaque prototype that must already be in the basis map (material_importer.py: levels\\dlc\\lockout\\shaders\\
metal_wall_white_flat). Forge Gulch has it from its Forge World build; Forge Cove did not, so the 57 pieces its four
Reach layouts use could not be added. This copies the named stock tags unchanged through native_assets.NativeAssets
(the same stock-asset route the converters use; original disc maps are read only) and nothing else.
The original map is never edited; the output is a new file, checked against the original Xbox 360 budget.
Tags added to a finished map are unnamed; the report lists their datums for stage_forge_layout_assets.py --tag-names.
Usage: add_stock_tags.py <map> <output> --tag rmsh:levels\\dlc\\lockout\\shaders\\metal_wall_white_flat [--tag ...]
       --mcc <any MCC cache, as the importer's source> --disc <disc maps folder> --report out.json
       [--reserve 0x80000] [--xex default.xex]
"""
import argparse, hashlib, json
from pathlib import Path
from map_builder import MapBuilder
from cache_registry import CacheRegistry
from cache_reader import Cache
from tag_importer import TagImporter
from native_assets import NativeAssets
from build_scenario_checkpoint import resource_salt
from console_cache_limits import inspect_native_budget

ROOT = Path(__file__).resolve().parents[4]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('map', type=Path); p.add_argument('output', type=Path)
    p.add_argument('--tag', action='append', required=True, help='group:name')
    p.add_argument('--mcc', type=Path, required=True)
    p.add_argument('--disc', type=Path, required=True)
    p.add_argument('--report', type=Path, required=True)
    p.add_argument('--reserve', type=lambda v: int(v, 0), default=0x80000)
    p.add_argument('--xex', type=Path, default=Path('C:/Programming/GitHub/OpenH3M/.local/xenia-canary/game-local/default.xex'))
    a = p.parse_args()
    for out in (a.output, a.report):
        if out.exists() or not out.resolve().is_relative_to(ROOT):
            raise SystemExit('outputs must be new paths inside the repository')
    keys = [tuple(t.split(':', 1)) for t in a.tag]
    salt = resource_salt(a.xex)
    mcc = Cache(a.mcc, True)
    b = MapBuilder(str(a.map), a.reserve)
    try:
        r = CacheRegistry(b, salt)
        r.recycle_old_tables()   # the old copies of the tables finalize() rewrites
        existing = {(t['group'], b.cache.name(i)) for i, t in b.cache.tags.items()}
        i = TagImporter(mcc, r, disc_maps=a.disc)
        native = NativeAssets(i, a.disc)
        added = []
        for key in keys:
            if key in existing:
                raise ValueError('already in the map: %s:%s' % key)
            result = native.import_named(key)
            if result is None:
                raise ValueError('not on the disc maps: %s:%s' % key)
            added.append(dict(tag='%s:%s' % key, datum=hex(result[1])))
        r.finalize()
        metadata_used = b.used
        payload = b.finish(salt)
    finally:
        b.close(); mcc.close()
    a.output.write_bytes(payload)
    check = Cache(str(a.output))
    try:
        # Tags added to a finished map are unnamed (names cover only the original tag count, cache_reader.name), so the
        # report's `added` list is how later tools find them (stage_forge_layout_assets.py --tag-names).
        for x in added:
            t = check.tags.get(int(x['datum'], 16) & 65535)
            if not t or t['group'] != x['tag'].split(':', 1)[0] or (t['salt'] << 16 | int(x['datum'], 16) & 65535) != int(x['datum'], 16):
                raise ValueError('added tag not found in the output: %s' % x)
        budget = inspect_native_budget(check, a.output)
    finally:
        check.close()
    report = dict(source=str(a.map), output=str(a.output), source_bytes=a.map.stat().st_size, output_bytes=len(payload),
                  sha256=hashlib.sha256(payload).hexdigest(), added=added, dependencies=i.added,
                  metadata_used=metadata_used, within_360_limit=budget['file']['within_limit'])
    a.report.write_text(json.dumps(report, indent=1))
    print(json.dumps({k: report[k] for k in ('source_bytes', 'output_bytes', 'metadata_used', 'within_360_limit')}),
          [x['tag'] for x in added], len(i.added), 'tags copied')


if __name__ == '__main__':
    main()
