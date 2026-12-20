"""Void's sky as a Halo 3 sky object for Impact, built with the official H3EK tools (user 2026-12-04: "Reuse void's skybox").
Input: sky_source.py's export of ElDewrito's sky_void (geometry, shader values, textures) in .local\\impact\\sky.
  textures  each DDS -> data\\levels\\test\\impact\\sky\\bitmaps\\<name>.tif -> `tool bitmaps` (same pixels; the one name
            clash, sky_wafer's reach_planet_mask, is kept as wafer_reach_planet_mask), each then set to Void's own format
            and colour curve and reimported (`tool reimport-bitmaps-single`; see void_bitmap below)
  geometry  sky_void.obj -> data\\levels\\test\\impact\\sky\\render\\sky.jms (JMS 8210, one node, units x100, as
            Reflection's sky) -> `tool render levels\\test\\impact\\sky final`; materials are the shader names
  shaders   one H3EK shader per material, options = the Halo 3 template Void's own conversion chose for it
            (tools\\ho2h3 log: Halo Online material model 'none' becomes diffuse-only where Halo 3 has no such template),
            each constant and animated parameter copied: texture scale/offset as constant scale/translation functions,
            colours and reals as constant functions, Halo Online's animated functions (scrolling, flashing) with their
            values unchanged, put in the kit's stored form (to_kit)
  object    copies of stock levels\\multi\\zanzibar\\sky\\sky.model / sky.scenery pointing at the new render model
            (as Awash's make_sky.py); sky lights: sky_lights.py.
Usage: build_sky.py"""
import json, os, subprocess, sys
from pathlib import Path
from PIL import Image
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\tombstone\tagedit')
import te
B = chr(92); wp = lambda *p: B.join(p)
R = Path(r'C:\Programming\GitHub\OpenH3M'); K = R / '.local' / 'h3ek-source'; SRC = R / '.local' / 'impact' / 'sky'
SKY = wp('levels', 'test', 'impact', 'sky'); ZS = wp('levels', 'multi', 'zanzibar', 'sky')
DATA = K / 'data' / 'levels' / 'test' / 'impact' / 'sky'
env = dict(os.environ); env['TEMP'] = env['TMP'] = str(K / 'temp')


def tool(*a):
    r = subprocess.run([str(K / 'tool.exe'), *a], cwd=K, env=env, stdin=subprocess.DEVNULL, capture_output=True, creationflags=0x08000000)
    out = (r.stdout + r.stderr).decode('latin-1'); (SRC / ('tool-' + a[0] + '.log')).write_text(out)
    errs = [l for l in out.splitlines() if 'ERROR' in l or 'FATAL' in l or 'WARNING' in l]
    print(a[0], 'rc', r.returncode, errs[:6]); return out


shaders = json.loads((SRC / 'shaders.json').read_text())
# Halo 3 templates Void's conversion chose (tools\ho2h3 output, .local\ho2h3out\void.map.log.txt)
H3 = {}
for line in (R / '.local' / 'ho2h3out' / 'void.map.log.txt').read_text(errors='replace').splitlines():
    if line.startswith('shader: ') and '->' in line:
        H3[line.split()[1].rsplit('.', 1)[0]] = line.split('->')[1].split()[0].rstrip(',').split(B)[-1]

# textures
def load_dds(p):
    """A DDS from ho2h3 bitmprobe as a PIL image. Single-channel sources are brightness: 8-bit luminance (Y8, pixel format
    flag 0x20000) and 16-bit luminance + alpha (A8Y8: masks 0xFF and 0xFF00). PIL reads both as a red channel only, which
    made the veins, edge glows, star twinkle and sun flare red-only textures (seen 2026-12-04 against Void in the PC port);
    they are read here as grey ('L') and grey + alpha ('LA'), which is how the game samples them (Y replicated to RGB)."""
    import struct
    h = open(p, 'rb').read()
    height, width = struct.unpack_from('<II', h, 12); flags, fourcc, bits, rm, gm, bm, am = struct.unpack_from('<I4sIIIII', h, 80)
    if fourcc == bytes(4) and bits == 8 and rm == 0xFF and not gm and not bm:
        return Image.frombytes('L', (width, height), h[128:128 + width * height])
    if fourcc == bytes(4) and bits == 16 and rm == 0xFF and am == 0xFF00 and not gm and not bm:
        return Image.frombytes('LA', (width, height), h[128:128 + 2 * width * height])
    return Image.open(p)


(DATA / 'bitmaps').mkdir(parents=True, exist_ok=True)
tex_name = {}
srcs = sorted({t for s in shaders.values() for t in s['tex'].values() if not t.startswith('shaders' + chr(92))})
for t in srcs:
    base = t.split(B)[-1]
    # same file name in two source folders (reach_planet_mask: sky_corvette and sky_wafer): the sky_corvette one keeps its
    # name, the other takes its folder's name as a prefix
    clash = sum(x.split(B)[-1] == base for x in srcs) > 1 and B + 'sky_corvette' + B not in t
    tex_name[t] = (t.split(B)[-3].replace('sky_', '') + '_' + base) if clash else base
    load_dds(SRC / 'dds' / t.replace(B, '_') / (base + '.dds')).save(DATA / 'bitmaps' / (tex_name[t] + '.tif'))
assert len(set(tex_name.values())) == len(tex_name)
tool('bitmaps', wp(SKY, 'bitmaps'))


def void_bitmap(t):
    """Void's own stored format and colour curve for a source texture (its converted map, ho2h3 fielddump)."""
    import re
    p = SRC / 'void-bitmaps' / (t.replace(B, '_') + '.txt'); p.parent.mkdir(exist_ok=True)
    if not p.exists():
        r = subprocess.run(['dotnet', str(R / '.local' / 'asset-tools' / 'temp' / 'ho2h3' / 'ho2h3.dll'), 'fielddump',
                            str(R / '.local' / 'ho2h3out' / 'void.map'), 'bitm', t, '80'], capture_output=True, text=True, check=True)
        p.write_text(r.stdout)
    s = p.read_text()
    return re.search(r'/Images\[0\]/Format = (\w+)', s).group(1), re.search(r'/Images\[0\]/Curve = (\w+)', s).group(1)


# Each texture is stored as Void stores it: same format, same colour curve, same bytes (checked 2026-12-04 by exporting the
# kit tags, tool export-bitmap-tga). Left to itself the kit's 'choose best' compressed everything to DXT, marked some
# textures linear and on doing so re-encoded their pixels from sRGB to linear (source level 64 -> 14), and marked others sRGB.
# Void's linear textures (planet edge glows and masks, glass detail and noise, star twinkle) hold raw linear bytes: the
# kit's 'Blend Map (linear for terrains)' usage stores them as given with the linear curve. Void's xRGB textures: 'force
# PRETTY' keeps the bytes and marks them sRGB, which the converter reads with the 360's gamma fetch, as xRGB is read
# (encode_bitmap.texture_gpu_format). That gamma fetch is applied to colour formats only, so Void's xRGB 8-bit monochrome
# textures (vein ring, sun flare, glass flashes and glow) are stored as uncompressed colour: the same values, read the same way.
FMT = {'Dxt1': 'DXT1 (Compressed Color + Color-Key Alpha)', 'Dxt5': 'DXT5 (Compressed Color + Compressed 8-bit Alpha)',
       'A8R8G8B8': '24-bit Color + 8-bit Alpha', 'Y8': '8-bit Monochrome', 'A8Y8': '8-bit Monochrome + 8-bit Alpha'}
bm_ops = []
for t in srcs:
    fmt, curve = void_bitmap(t)
    tag = wp(SKY, 'bitmaps', tex_name[t] + '.bitmap')
    if curve == 'Linear': usage, mode, kfmt = 'Blend Map (linear for terrains)', 'choose best', FMT[fmt]
    elif curve == 'xRGB': usage, mode, kfmt = 'Diffuse Map', 'force PRETTY', FMT['A8R8G8B8' if fmt in ('Y8', 'A8Y8') else fmt]
    else: raise ValueError(t + ': unexpected curve ' + curve)
    bm_ops += [{'op': 'set', 'tag': tag, 'field': 'Usage', 'value': usage}, {'op': 'set', 'tag': tag, 'field': 'curve mode', 'value': mode},
               {'op': 'set', 'tag': tag, 'field': 'force bitmap format', 'value': kfmt}]
te.edit(bm_ops)
for t in srcs: tool('reimport-bitmaps-single', wp(SKY, 'bitmaps', tex_name[t]))

# geometry
short = {s: s.split(B)[-1] for s in shaders}
order = list(shaders)
pos, uvs, nrm, tris, mat = [], [], [], [], None
for line in (SRC / 'sky_void.obj').read_text().splitlines():
    p = line.split()
    if not p: continue
    if p[0] == 'v': x, y, z = map(float, p[1:4]); pos.append((x * 100, -z * 100, y * 100))
    elif p[0] == 'vt': uvs.append((float(p[1]), float(p[2])))
    elif p[0] == 'vn': x, y, z = map(float, p[1:4]); nrm.append((x, -z, y))
    elif p[0] == 'usemtl': mat = order.index(p[1].replace('/', B))
    elif p[0] == 'f': tris.append((mat, [int(c.split('/')[0]) - 1 for c in p[1:4]]))
L = [';### VERSION ###', '8210', '', ';### NODES ###', '1', 'b_zanzibar', '-1', '0.0\t0.0\t0.0\t1.0', '0.0\t0.0\t0.0',
     '', ';### MATERIALS ###', str(len(order))]
for i, s in enumerate(order): L += [short[s], '(%d) L5 sky 1' % (i + 1)]   # one region (a render model holds at most 16)
L += ['', ';### MARKERS ###', '0', '', ';### INSTANCE XREF PATHS ###', '0', '', ';### INSTANCE MARKERS ###', '0', '',
      ';### VERTICES ###', str(len(pos))]
for p, n, u in zip(pos, nrm, uvs):
    L += ['%.6f\t%.6f\t%.6f' % p, '%.6f\t%.6f\t%.6f' % n, '1', '0', '1.0', '1', '%.6f\t%.6f' % u]
L += ['', ';### TRIANGLES ###', str(len(tris))]
for m, v in tris: L += [str(m), '%d\t%d\t%d' % tuple(v)]
for sec in ('SPHERES', 'BOXES', 'CAPSULES', 'CONVEX SHAPES', 'RAGDOLLS', 'HINGES', 'CAR_WHEEL', 'POINT_TO_POINT', 'PRISMATIC'):
    L += ['', ';### %s ###' % sec, '0']
L += ['', ';### BOUNDING SPHERE ###', '0', '']
(DATA / 'render').mkdir(parents=True, exist_ok=True); (DATA / 'render' / 'sky.jms').write_text('\n'.join(L), encoding='utf-8')
print('sky.jms', len(pos), 'vertices', len(tris), 'triangles', len(order), 'materials')

# shaders
def const(v): return ('01200000' + bytes(__import__('struct').pack('<ff', v, 1.0)).hex().upper()).ljust(64, '0')
def colour(c):
    # Halo argb_color: a little-endian 0xAARRGGBB word (bytes B, G, R, A)
    q = [max(0, min(255, round(x * 255))) for x in c]
    return ('01200200' + bytes([q[2], q[1], q[0], q[3] if len(q) > 3 else 255]).hex().upper()).ljust(64, '0')
def to_kit(h):
    """Halo Online function data -> the H3EK's stored form. Same format, three differences (found 2026-12-04 by reading
    back kit saves and stock kit shaders): the flag byte carries Halo Online's 0x10 bit, which the kit drops; bytes 20-27
    (Halo Online's 0.001/0.002) are zero in the kit; and a periodic function (type 3) is stored as a 112-byte block - its
    20-byte periodic record twice, then the default record (one, frequency 1, phase 0, 0..1), padded with CD - as in the
    stock lightning and plasma_wall shaders. Written in Halo Online's short form, the kit reset the periodic record to
    the default on save, which stopped the sky's glass flashes."""
    b = bytearray.fromhex(h)
    if b[1] & 0x10: b[1] -= 0x10
    b[20:28] = bytes(8)
    if b[0] == 3:
        size = int.from_bytes(b[28:32], 'little'); assert size == 20 and not b[1] & 1, ('ranged periodic not handled', h)
        rec = bytes(b[32:52]); default = bytes.fromhex('00CDCDCD0000803F00000000000000000000803F')
        b = b[:32] + rec + rec + default; b += bytes([0xCD]) * (112 - len(b))
    return b.hex().upper()


ANIM = {'TranslationX': 'translation x', 'TranslationY': 'translation y', 'Color': 'color', 'Value': 'value',
        'ScaleUniform': 'scale uniform', 'ScaleX': 'scale x', 'ScaleY': 'scale y', 'FrameIndex': 'frame index', 'Alpha': 'alpha'}
SH = wp(SKY, 'shaders') + B; RM = 'Struct:render_method[0]/'
ops, report = [], {}
for s, d in shaders.items():
    tag = SH + short[s] + '.shader'
    opts = [int(x) for x in H3[s].strip('_').split('_')]
    ops += [{'op': 'copy', 'from': wp(ZS, 'shaders', 'sundisk.shader'), 'to': tag, 'overwrite': True},
            {'op': 'clear', 'tag': tag, 'block': RM + 'Block:options'}, {'op': 'add', 'tag': tag, 'block': RM + 'Block:options', 'count': 13},
            {'op': 'clear', 'tag': tag, 'block': RM + 'Block:parameters'}]
    ops += [{'op': 'set', 'tag': tag, 'field': RM + f'Block:options[{i}]/short', 'value': str(v)} for i, v in enumerate(opts)]
    params = []   # (name, type, bitmap, [(anim type, period, data)])
    animated = {}
    for a in d['anim']: animated.setdefault(a['param'], []).append(a)
    names = list(dict.fromkeys(list(d['tex']) + list(d['real']) + list(animated)))
    for n in names:
        an = [(ANIM[a['type']], a['period'], to_kit(a['data'])) for a in animated.get(n, [])]
        done = {x[0] for x in an}
        r = d['real'].get(n)
        if n in d['tex']:
            bm = d['tex'][n]
            bm = wp(SKY, 'bitmaps', tex_name[bm] + '.bitmap') if bm in tex_name else bm + '.bitmap'
            if r:
                sx, sy, tx, ty = r
                if sx == sy and not done & {'scale x', 'scale y'}: an.append(('scale uniform', 0, const(sx)))
                else:
                    if 'scale x' not in done: an.append(('scale x', 0, const(sx)))
                    if 'scale y' not in done: an.append(('scale y', 0, const(sy)))
                if tx and 'translation x' not in done: an.append(('translation x', 0, const(tx)))
                if ty and 'translation y' not in done: an.append(('translation y', 0, const(ty)))
            params.append((n, 'bitmap', bm, an))
        elif n.endswith('_color'):
            if r and 'color' not in done: an.append(('color', 0, colour(r)))
            params.append((n, 'argb color' if n == 'albedo_color' else 'color', '', an))
        else:
            if r and 'value' not in done: an.append(('value', 0, const(r[0])))
            params.append((n, 'real', '', an))
    ops.append({'op': 'add', 'tag': tag, 'block': RM + 'Block:parameters', 'count': len(params)})
    for i, (n, ty, bm, an) in enumerate(params):
        P = RM + f'Block:parameters[{i}]/'
        ops += [{'op': 'set', 'tag': tag, 'field': P + 'parameter name', 'value': n},
                {'op': 'set', 'tag': tag, 'field': P + 'parameter type', 'value': ty}]
        if bm: ops.append({'op': 'set', 'tag': tag, 'field': P + 'bitmap', 'value': bm})
        if an: ops.append({'op': 'add', 'tag': tag, 'block': P + 'Block:animated parameters', 'count': len(an)})
        for j, (at, per, data) in enumerate(an):
            A = P + f'Block:animated parameters[{j}]/'
            ops += [{'op': 'set', 'tag': tag, 'field': A + 'type', 'value': at},
                    {'op': 'set', 'tag': tag, 'field': A + 'time period', 'value': repr(float(per))},
                    {'op': 'set', 'tag': tag, 'field': A + 'Struct:function[0]/data', 'value': data}]
    report[short[s]] = {'template': H3[s], 'source_template': d['template'], 'parameters': [(n, ty, bm, [x[0] for x in an]) for n, ty, bm, an in params]}
(SRC / 'shaders-h3.json').write_text(json.dumps(report, indent=1))
te.edit(ops, timeout=1800)
print(len(shaders), 'shaders written')
tool('render', SKY, 'final')
te.edit([
    {'op': 'copy', 'from': wp(ZS, 'sky.model'), 'to': wp(SKY, 'impact_sky.model'), 'overwrite': True},
    {'op': 'set', 'tag': wp(SKY, 'impact_sky.model'), 'field': 'render model', 'value': wp(SKY, 'sky.render_model')},
    {'op': 'copy', 'from': wp(ZS, 'sky.scenery'), 'to': wp(SKY, 'impact_sky.scenery'), 'overwrite': True},
    {'op': 'set', 'tag': wp(SKY, 'impact_sky.scenery'), 'field': 'Struct:object[0]/model', 'value': wp(SKY, 'impact_sky.model')},
])
subprocess.run([sys.executable, str(Path(__file__).with_name('sky_lights.py'))], check=True)
print('sky done')
