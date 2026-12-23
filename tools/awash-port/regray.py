"""Rebuild the UNSC pieces' colour maps in slate gray (slate.py) from the kit's exported textures, for a level whose pieces
are already built (make_pieces.py does the same on a full build). Usage: regray.py <level> [prefix ...] [--mix <level>]"""
import io, subprocess, sys, time
from pathlib import Path
from PIL import Image
import slate
R = Path(r'C:\Programming\GitHub\OpenH3M'); K = R / '.local/h3ek-source'; TEX = R / '.local/forge-compare/tex'
def dds_image(path):   # as make_pieces.py: sRGB formats read as their plain twins
    d = bytearray(Path(path).read_bytes())
    if d[84:88] == b'DX10':
        f = int.from_bytes(d[128:132], 'little'); f = {29: 28, 72: 71, 75: 74, 78: 77, 91: 87, 93: 88, 99: 98}.get(f, f); d[128:132] = f.to_bytes(4, 'little')
        if f in (87, 88):
            h, w = int.from_bytes(d[12:16], 'little'), int.from_bytes(d[16:20], 'little')
            return Image.frombytes('RGBA', (w, h), bytes(d[148:148 + w * h * 4]), 'raw', 'BGRA')
    return Image.open(io.BytesIO(bytes(d)))
mix = sys.argv.pop(sys.argv.index('--mix') + 1) if '--mix' in sys.argv else None   # another level's gray (tools/impact-port/build.sh)
if mix: sys.argv.remove('--mix')
level = sys.argv[1]; slate.use(mix or level); prefixes = tuple(sys.argv[2:]) or ('fw_unsc_c_', 'fi_unsc_c_')
D = K / 'data/levels/test' / level / 'objects/shared/bitmaps'
for f in sorted(D.glob('*.tif')):
    s = f.stem
    if not s.startswith(prefixes) or s.endswith('_zbump') or 'decals' in s: continue
    old = Image.open(f); old.load(); src = TEX / (s + '_00_00.tga')
    if not src.exists(): print('no source texture:', s); continue
    # maps stored gamma-encoded were taken from the DDS export (make_pieces.py)
    dds = TEX / 'dds' / (s + '_00_00.dds'); im = dds_image(dds) if dds.exists() else Image.open(src)
    im = slate.slate(im.convert(old.mode).resize(old.size, Image.LANCZOS), s); old.close()
    tmp = f.with_suffix('.new'); im.save(tmp, 'TIFF')
    for _ in range(20):
        try: tmp.replace(f); break
        except OSError: time.sleep(.5)
    else: raise SystemExit('could not write ' + str(f))
    print(s, im.size)
r = subprocess.run([str(K / 'tool.exe'), 'bitmaps', '\\'.join(['levels', 'test', level, 'objects', 'shared', 'bitmaps'])], cwd=K, capture_output=True, creationflags=0x08000000)
print('bitmaps', r.returncode, r.stdout.decode('latin-1')[-200:])
