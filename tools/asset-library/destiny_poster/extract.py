r"""Destiny Awaits poster (user 2026-12-01): read the original Xbox 360 ODST poster textures, read-only, from the user's
own ODST disc 1 (C:\X360\ISOs\ODST\maps\l300.map, Coastal Highway), decal levels\atlas\shared\decals\interior\poster_asklon
(the "DESTINY AWAITS" / Asklon version; the Halo: MCC release replaced it with "FOR HER" / Misriah).
Writes the base mip of each as a TIFF into the asset kit's data folder. Usage: extract.py"""
import io, struct, sys
from pathlib import Path
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\warlock-conversion\snapshot\tools')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cache_reader import Cache
from resource_reader import Resource
from xbox_bitmap import untile_base, addresses
import numpy as np
from PIL import Image
import kit
B = chr(92)
D = Path(r'C:\X360\ISOs\ODST\maps')
SHARED = {'maps' + B + 'shared.map': D / 'shared.map', 'maps' + B + 'campaign.map': D / 'campaign.map'}
OUT = kit.DATA / 'objects' / 'scenery' / 'destiny_poster' / 'bitmaps'; OUT.mkdir(parents=True, exist_ok=True)
FOURCC = {14: b'DXT1', 15: b'DXT3', 16: b'DXT5', 33: b'ATI2'}
def ctx1(payload, w, h):
    # CTX1 (Xbox 360 two-channel normal compression): 8-byte blocks, untiled like DXT1 (8-in-16 swapped); after the
    # swap each block is X0 Y0 X1 Y1 then 32 bits of 2-bit indices (texel 0 in the low bits); palette c0, c1, 2:1, 1:2
    wb, hb = (w + 3) // 4, (h + 3) // 4; pos = addresses(wb, hb, 8).reshape(-1)
    blk = np.frombuffer(payload, np.uint8)[pos[:, None] + np.arange(8)].reshape(-1, 4, 2)[:, :, ::-1].reshape(-1, 8)
    e = blk[:, :4].astype(float); idx = blk[:, 4:8].astype(np.uint32)
    bits = idx[:, 0] | (idx[:, 1] << 8) | (idx[:, 2] << 16) | (idx[:, 3] << 24)
    pal = np.stack([e[:, 0:2], e[:, 2:4], (2 * e[:, 0:2] + e[:, 2:4]) / 3, (e[:, 0:2] + 2 * e[:, 2:4]) / 3], 1)
    out = np.zeros((hb * 4, wb * 4, 2))
    for t in range(16):
        k = (bits >> (2 * t)) & 3; v = pal[np.arange(len(k)), k].reshape(hb, wb, 2)
        out[t // 4::4, t % 4::4] = v
    return out[:h, :w]
def decode(raw, w, h, fmt):
    if fmt == 11: return Image.frombytes('RGBA', (w, h), raw, 'raw', 'ARGB')
    hdr = b'DDS ' + struct.pack('<IIIIIII', 124, 0x1007, h, w, 0, 0, 0) + bytes(44) + struct.pack('<II4s', 32, 4, FOURCC[fmt]) + bytes(20) + struct.pack('<I', 0x1000) + bytes(16)
    return Image.open(io.BytesIO(hdr + raw))
c = Cache(str(D / 'l300.map'))
for src, dst in (('poster_asklon', 'destiny_poster'), ('poster_asklon_bump', 'destiny_poster_bump')):
    name = B.join(['levels', 'atlas', 'shared', 'decals', 'interior', src])
    i, t = next((i, t) for i, t in c.tags.items() if t['group'] == 'bitm' and c.name(i) == name)
    row = c.block(t['offset'] + 96, 48)[0]; w, h = c.unpack('HH', row + 4); fmt = c.unpack('H', row + 12)[0]
    r = Resource(c, c.u(c.block(t['offset'] + 140, 8)[0]), shared_paths=SHARED)
    sizes = [r.unpack('I', o)[0] for o in (0, 20)]
    seg = 1 if len(r.raw) > 1 and sizes[1] and len(r.raw[1]) >= sizes[1] else 0
    if fmt == 34:
        xy = ctx1(bytes(r.raw[seg]), w, h) / 255 * 2 - 1
        z = np.sqrt(np.clip(1 - (xy ** 2).sum(-1), 0, 1))
        im = Image.fromarray((np.dstack([xy, z]) * 127.5 + 127.5).clip(0, 255).astype(np.uint8))
    else:
        im = decode(untile_base(r.raw[seg], w, h, fmt), w, h, fmt)
    print(src, w, h, 'format', fmt, im.mode)
    if fmt == 33:   # two-channel normal map (X, Y): rebuild Z for a standard RGB normal map
        import numpy as np
        a = np.asarray(im.convert('RGB')).astype(float) / 255 * 2 - 1; x, y = a[..., 0], a[..., 1]
        z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1)); im = Image.fromarray((np.stack([x, y, z], -1) * 127.5 + 127.5).astype(np.uint8))
    im.save(OUT / (dst + '.tif'))
