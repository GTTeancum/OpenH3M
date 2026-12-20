"""Stage distinct DLC identities; output is an unsigned test payload, not STFS."""
import argparse
import hashlib
import json
import struct
from pathlib import Path
from cache_integrity import finalize_cache
from cache_reader import Cache
from build_scenario_checkpoint import resource_salt
from console_cache_limits import inspect_native_budget, require_native_budget

MAPS = [('lockout', 'warlock', 'Warlock', 1520),
        ('zanzibar', 'resuscitation', 'Resuscitation', 1030),
        ('chillout', 'prisoner', 'Prisoner', 1600),
        ('sandbox', 'forge_gulch', 'Forge Gulch', 1730)]
ADDITIONAL_MAPS = [('sandbox', 'forge_island', 'Forge Cove', 1731),
                   ('chillout', 'chiron', 'Chiron TL-34', 1732),
                   ('zanzibar', 'rodentia', 'Rodentia', 1734),
                   ('zanzibar', 'boarding_action', 'Boarding Action', 1735),
                   ('zanzibar', 'lockout_classic', 'Lockout', 1738),
                   # Elongation: Halo 2 port replacing the 3longation MCC remake (user 2026-11-26); new ID so 3longation saves don't attach
                   ('zanzibar', 'elongation', 'Elongation', 1759),
                   ('zanzibar', 'sanctuary', 'Sanctuary', 1742),
                   ('zanzibar', 'powerhouse', 'Powerhouse', 1746),
                   ('zanzibar', 'sky_bridge', 'Sky Bridge', 1747),
                   ('zanzibar', 'desolation', 'Desolation', 1748),
                   ('zanzibar', 'foundation', 'Foundation', 1749),
                   ('zanzibar', 'relic', 'Relic', 1750),
                   ('zanzibar', 'tombstone', 'Tombstone', 1751),
                   ('zanzibar', 'beavercreek', 'Beaver Creek', 1758),
                   # Headlong: straight Halo 2 port (H2EK -> H3EK), 2026-11-28; tools\headlong-port\README.md
                   ('zanzibar', 'headlong', 'Headlong', 1760),
                   # ho2h3 (ElDewrito Reach mods / canvas), user 2026-11-24: deliver as DLC
                   # Reflection: the ho2h3 conversion (guardian basis) with the H3EK-built collision swapped in (user
                   # 2026-11-28, tools\ho2h3\CollSwap.cs); the kit-only rebuild (tools\reflection-rebuild) used zanzibar
                   ('guardian', 'reflection', 'Reflection', 1756),
                   ('isolation', 'sword_base', 'Sword Base', 1757),
                   # Void, renamed Installation 08 (user 2026-12-04) with the Halo campaign's warthog-run sky; same internal
                   # name and map ID, so Void's saved Forge layouts still attach
                   ('sandbox', 'void', 'Installation 08', 1755),
                   # Penance (Reach cex_damnation): ho2h3 conversion (riverworld basis) with the H3EK-built collision
                   # from the HREK source swapped in, cave-rock collision simplified (user 2026-11-28); tools\penance-port
                   ('riverworld', 'penance', 'Penance', 1761),
                   # Awash (Halo 2 Anniversary Forge map, H2AMPEK -> H3EK), prototype 2026-12-01; tools\awash-port\README.md
                   ('zanzibar', 'awash', 'Awash', 1762),
                   # Turf: straight Halo 2 port (H2EK -> H3EK) as Headlong, 2026-12-03; tools\turf-port\README.md
                   ('zanzibar', 'turf', 'Turf', 1763),
                   # Impacted (from Halo 4's Impact; not a 1:1 port, so renamed, user 2026-12-04): Halo 4 Forge map's scenery on a Forge canvas (H4EK -> H3EK), Void's sky, 2026-12-04; tools\impact-port
                   ('zanzibar', 'impact', 'Impacted', 1764),
                   # Quad Cube: four-cube prototype for sealed maps in one void (user 2026-12-18); test only, tools\quadcube
                   ('zanzibar', 'quadcube', 'Quad Cube Test', 1765),
                   # Halo 1 bundle: Boarding Action, Prisoner, Chiron TL-34 as layouts of one map (literal Halo 1 ports,
                   # user 2026-12-18); test only, tools\h1-port
                   ('zanzibar', 'h1bundle', 'Halo CE Bundle Test', 1766)]


# Map IDs already used by custom packages built outside this list (user's installed set, 2026-11-26): Reactor 1752,
# Dead Calm 1753, Edge 1754. Duplicate IDs hide one of the two maps in the game's map list.
RESERVED_IDS = {1752: 'Reactor', 1753: 'Dead Calm', 1754: 'Edge'}
_ids = [row[3] for row in MAPS + ADDITIONAL_MAPS]
if len(set(_ids)) != len(_ids) or set(_ids) & set(RESERVED_IDS):
    raise SystemExit('Duplicate custom map ID in the DLC map list')


def fixed(data, offset, length, text, encoding='ascii'):
    value = text.encode(encoding)
    terminator = 2 if encoding == 'utf-16-be' else 1
    if len(value) + terminator > length:
        raise ValueError('String too long')
    data[offset:offset+length] = value.ljust(length, b'\0')


def build(converted, stock, output, maps=MAPS, sources=None):
    if output.exists():
        raise ValueError('Output exists; review/remove old staging before rebuilding')
    stock_ids = set()
    for path in (stock / 'info').glob('*.mapinfo'):
        data = path.read_bytes()
        if data[0x30:0x34] == b'levl':
            stock_ids.add(struct.unpack_from('>I', data, 0x3C)[0])
    for _, _, _, map_id in maps:
        if map_id in stock_ids:
            raise ValueError(f'Map ID {map_id} already used by stock content')
    # A host-loadable checkpoint is not necessarily valid for the native
    # cached-file/variant tables. Check every member before staging any payload.
    selected_sources, budgets = {}, {}
    for slot, name, _, _ in maps:
        source = (sources or {}).get(name, converted / ((name if name == 'forge_island' else slot) + '.map'))
        selected_sources[name] = source
        cache = Cache(source)
        try:
            budgets[name] = require_native_budget(inspect_native_budget(cache, source))
        finally:
            cache.close()
    output.mkdir(parents=True)
    salt = resource_salt(stock.parent / 'default.xex')
    report = {'status': 'staged, not runtime validated or signed', 'maps': []}
    for slot, name, title, map_id in maps:
        source = selected_sources[name]
        with_source = Cache(source)
        try:
            scenarios = [t for t in with_source.tags.values() if t['group'] == 'scnr']
            if len(scenarios) != 1:
                raise ValueError('Expected one scenario')
            scenario_offset = scenarios[0]['offset']
            if not (with_source.start <= scenario_offset
                    and scenario_offset + 12 <= with_source.start + with_source.u(0x490)):
                raise ValueError('Scenario identity outside metadata section')
            old_id = with_source.u(scenario_offset + 8)
            header_name = with_source.data[0x18C:0x1AC].split(b'\0')[0]
            if header_name != slot.encode():
                raise ValueError('Unexpected source identity')
            data = bytearray(with_source.data)
        finally:
            with_source.close()
        dest = output / (name + '.map')
        fixed(data, 0x18C, 32, name)
        fixed(data, 0x1B0, 256, 'levels\\dlc\\' + name + '\\' + name)
        struct.pack_into('>I', data, scenario_offset + 8, map_id)
        # The DLC identity is a metadata edit AFTER MapBuilder.finish(). Do not
        # merely adjust the old XOR/header hash: both metadata digests must
        # describe these final bytes, including any corrected page counts.
        finalization = finalize_cache(data, salt)
        dest.write_bytes(data)
        del data
        info = bytearray((stock / 'info' / (slot + '.mapinfo')).read_bytes())
        if info[0x30:0x34] != b'levl' or info[0x4D80:0x4D84] != b'_eof':
            raise ValueError('Unexpected retail mapinfo layout')
        if struct.unpack_from('>I', info, 0x3C)[0] != old_id:
            raise ValueError('Scenario and mapinfo identity mismatch')
        struct.pack_into('>I', info, 0x3C, map_id)
        flags = struct.unpack_from('>I', info, 0x40)[0]
        struct.pack_into('>I', info, 0x40, flags | 0x80)
        for locale in range(12):
            fixed(info, 0x44 + locale*64, 64, title, 'utf-16-be')
            fixed(info, 0x344 + locale*256, 256,
                  title + ' - custom Halo 3 map.', 'utf-16-be')
        # build_dlc_previews.py must supply the matching native BLFs before packaging.
        fixed(info, 0xF44, 256, 'dlc_' + name)
        fixed(info, 0x1044, 256, name)
        # Preserve the retail EOF structure required by the mapinfo reader.
        # Signature bytes are explicitly zero, NOT a valid RSA signature. The
        # version-checked custom-content build skips only this mapinfo auth call.
        info[0x4D80:] = struct.pack('>4sIHHIB', b'_eof', 273, 1, 1, 0x4D80, 3) + bytes(256)
        (output / (name + '.mapinfo')).write_bytes(info)
        with dest.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        report['maps'].append(dict(name=name, title=title, map_id=map_id,
                                   original_slot=slot, original_id=old_id,
                                   bytes=dest.stat().st_size,
                                   sha256=digest,
                                   cache_finalization=finalization,
                                   serialized_console_budget=budgets[name],
                                   preview='dlc_' + name, authentication='RSA layout, unsigned zero signature'))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--converted', required=True, type=Path)
    parser.add_argument('--stock', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--map', action='append', choices=[row[1] for row in MAPS + ADDITIONAL_MAPS],
                        help='Stage only named maps; default retains the original four-map workflow')
    parser.add_argument('--source-map', type=Path, help='Explicit converted source for one selected map')
    args = parser.parse_args()
    selected = [row for row in MAPS + ADDITIONAL_MAPS if row[1] in args.map] if args.map else MAPS
    if args.source_map and len(selected) != 1:
        parser.error('--source-map requires exactly one --map')
    report = build(args.converted, args.stock, args.output, selected,
                   {selected[0][1]: args.source_map} if args.source_map else None)
    args.report.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
