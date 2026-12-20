r"""An MCC saved Reach map variant (LocalFiles ...\HaloReach\Map\<guid>.mvar) as the plain BLF the readers take: MCC stores the
mvar chunk zlib-compressed in a '_cmp' chunk (1 byte, 4-byte size, zlib stream) and pads the file after '_eof'.
Usage: unpack_mcc_mvar.py <mcc .mvar> <output inside the repository>"""
import struct, sys, zlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]

def unpack(data):
    at, out = 0, b''
    while at + 12 <= len(data):
        sig = data[at:at + 4]; size = struct.unpack_from('>I', data, at + 4)[0]
        if size < 12: raise ValueError('bad chunk at %d' % at)
        out += zlib.decompress(data[at + 17:at + size]) if sig == b'_cmp' else data[at:at + size]
        if sig == b'_eof': return out
        at += size
    raise ValueError('no _eof chunk')

if __name__ == '__main__':
    out = Path(sys.argv[2]).resolve()
    if not out.is_relative_to(ROOT): raise ValueError('Output must stay inside the repository')
    out.write_bytes(unpack(Path(sys.argv[1]).read_bytes())); print(out, out.stat().st_size)
