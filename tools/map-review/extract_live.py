"""Unpack the flat payload of one of our LIVE packages (read only), so an installed map can be repackaged with only its
artwork changed (no map rebuild). Follows the STFS directory and block chains as verify_dlc_stfs.verify_payload reads them.
Usage: extract_live.py <package> <output folder inside the repository>"""
import struct, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/warlock-conversion/snapshot/tools'))
from verify_dlc_stfs import data_block, read_directory, table_block

def extract(package, out):
    out = Path(out).resolve()
    if not out.is_relative_to(ROOT): raise ValueError('Output must stay inside the repository')
    out.mkdir(parents=True, exist_ok=False)
    with open(package, 'rb') as stream:
        base, directory, _ = read_directory(stream); tables = {}
        for row_offset in range(0, len(directory), 64):
            row = directory[row_offset:row_offset + 64]
            if row[40] & 63 == 0: continue
            name = row[:row[40] & 63].decode('ascii')
            if Path(name).name != name: raise ValueError('Unexpected name ' + name)
            size = int.from_bytes(row[52:56], 'big'); index = int.from_bytes(row[47:50], 'little')
            with open(out / name, 'wb') as f:
                for n in range((size + 4095) // 4096):
                    stream.seek(base + data_block(index) * 4096); block = stream.read(4096)
                    f.write(block[:min(4096, size - n * 4096)])
                    physical = table_block(index, 0)
                    if physical not in tables: stream.seek(base + physical * 4096); tables[physical] = stream.read(4096)
                    info = struct.unpack_from('>I', tables[physical], index % 170 * 24 + 20)[0]
                    if info >> 30 != 2: raise ValueError('File block not allocated')
                    index = info & 0xFFFFFF
            print(name, size)

if __name__ == '__main__':
    extract(sys.argv[1], sys.argv[2])
