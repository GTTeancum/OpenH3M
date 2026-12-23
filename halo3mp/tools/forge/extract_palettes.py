"""Read the Forge scenery palette (piece name, object definition, model bounds) of the
Advanced Forge maps from their installed LIVE packages, for generate_magnet_tables.py.

Usage: python extract_palettes.py <content dir 00000002> <work dir inside repo> <out palettes.json>
A map's package is found by the map file inside it, whatever the package is called.
The repository reader tools/warlock-conversion/snapshot/tools is used read-only.
"""
import json
import sys
from pathlib import Path

REPO = Path('C:/Programming/GitHub/OpenH3M')
sys.path.insert(0, str(REPO / 'tools/warlock-conversion/snapshot/tools'))
from verify_dlc_stfs import read_directory, data_block  # noqa: E402
from cache_reader import Cache  # noqa: E402
from string_ids import StringTable  # noqa: E402

MAPS = {1730: 'forge_gulch.map', 1731: 'forge_cove.map', 1755: 'void.map'}
# Stock maps read straight from the shared game folder (read only): Sandbox, user 2026-11-29.
STOCK = {730: Path('C:/X360/OpenH3M/game/maps/sandbox.map')}
PALETTES = (0x20c, 0x218, 0x224)   # Halo 3 scenario scenery / teleporters / goals (Void spreads its pieces over all)


def reference(c, at, group, span):
    """Tag index of the first reference of this group in a tag's first bytes, or None."""
    for o in range(at, at + span, 4):
        if c.data[o:o + 4] == group:
            datum = c.u(o + 12)
            return None if datum == 0xffffffff else datum & 0xffff
    return None


def bounds(c, datum):
    """Render model bounds of an object [x0, x1, y0, y1, z0, z1], or None without a model."""
    model = reference(c, c.tags[datum & 0xffff]['offset'], b'hlmt', 0x100)
    render = reference(c, c.tags[model]['offset'], b'mode', 0x10) if model is not None else None
    if render is None:
        return None
    n, p = c.unpack('II', c.tags[render]['offset'] + 0x74)   # geometry compression
    return [round(v, 4) for v in c.unpack('6f', c.pointer(p) + 4)] if n else None


def pieces(path):
    c = Cache(path)
    strings = StringTable(c)
    scnr = next(t['offset'] for t in c.tags.values() if t['group'] == 'scnr')
    found = {}
    for block in PALETTES:
        n, p = c.unpack('II', scnr + block)
        at = c.pointer(p) if n else 0
        for k in range(n):
            datum = c.u(at + k * 0x30 + 12)
            found[strings.text(c.u(at + k * 0x30 + 16))] = {'tag': datum, 'bounds': bounds(c, datum)}
    c.data.close()
    c.file.close()
    return found


def extract(package, wanted, work):
    """Copy the wanted map file out of a package; its path, or None when the package holds another map."""
    with package.open('rb') as st:
        cb, cd, _ = read_directory(st)
        for off in range(0, len(cd), 64):
            row = cd[off:off + 64]
            name = row[:40].split(b'\0')[0].decode('latin-1')
            if name not in wanted:
                continue
            first, size = int.from_bytes(row[47:50], 'little'), int.from_bytes(row[52:56], 'big')
            with (work / name).open('wb') as w:
                for k in range((size + 4095) // 4096):
                    st.seek(cb + data_block(first + k) * 4096)
                    w.write(st.read(4096)[:min(4096, size - k * 4096)])
            return work / name
    return None


content, work, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
work.mkdir(parents=True, exist_ok=True)
result = {}
for package in sorted(p for p in content.iterdir() if p.is_file()):
    target = extract(package, set(MAPS.values()), work)
    if target is None:
        continue
    map_id = next(k for k, v in MAPS.items() if v == target.name)
    if str(map_id) in result:
        sys.exit('%s is in both %s and %s' % (target.name, result[str(map_id)]['package'], package.name))
    result[str(map_id)] = {'package': package.name, 'pieces': pieces(target)}
    target.unlink()
missing = [name for k, name in MAPS.items() if str(k) not in result]
if missing:
    sys.exit('not installed: ' + ', '.join(missing))
for map_id, path in STOCK.items():
    result[str(map_id)] = {'package': 'stock ' + path.name, 'pieces': pieces(path)}
for map_id, row in result.items():
    print(map_id, row['package'], len(row['pieces']), 'palette entries')
out.write_text(json.dumps(result, indent=1, sort_keys=True))
