"""Replace one exact byte pattern in a map file, refusing unless it occurs exactly once and the replacement is the same
length (so nothing else moves). The map's checksums must be re-sealed afterwards (any ReachPort set does it).
Used for data blobs ReachPort set cannot write (function curves). Usage: patch_bytes.py <map> <old hex> <new hex>"""
import mmap, sys
path, old, new = sys.argv[1], bytes.fromhex(sys.argv[2]), bytes.fromhex(sys.argv[3])
if len(old) != len(new):
    raise SystemExit('replacement must be the same length')
with open(path, 'r+b') as f, mmap.mmap(f.fileno(), 0) as m:
    first = m.find(old)
    if first < 0:
        raise SystemExit('pattern not found')
    if m.find(old, first + 1) >= 0:
        raise SystemExit('pattern occurs more than once; refused')
    m[first:first + len(new)] = new
    m.flush()
print(f'patched {len(new)} bytes at 0x{first:X}')
