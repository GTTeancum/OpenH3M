"""Forge World's underwater land bridge in Awash's ocean, as fixed level geometry (user 2026-12-22: "There is a piece of land
just under the water that connects the areas between Forge Cove and Forge Gulch. A sort of knee-high deep bridge ... place one
in the water somewhere in Awash (not forgeable) and match Forge World's relative depth").
Heights: Reach's own terrain (forge_halo collision surface, sandbar_terrain.py; the strip's top is 2.05, Forge World's water
2.1955, so 0.15 units = 1.5 ft deep), moved so Forge World's water plane is Awash's. Where Reach's strip runs into the shore and
the cliff (west/east), and above the strip's own height, it is capped at the strip and slopes down to the sea floor instead.
Material awash_sandbar: Forge World's beach sand (HREK forge_halo_beach_sand) in the vista islands' shader.
Writes the mesh into .local\\awash\\awash.ass as instance %!awash_sandbar (render + collision; '?' = lit per vertex:
per pixel it got about three pixels of the ocean-sized light map and came out black, 2026-12-22).
OFFSET is also Cyanic's --offset. Usage: sandbar.py"""
import copy, os, pickle, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
R = Path(r'C:\Programming\GitHub\OpenH3M'); K = R / '.local/h3ek-source'; W = R / '.local/awash'
sys.path.insert(0, str(R / 'tools/map-review/speed-review')); sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\tombstone\tagedit')
import ass_io
WATER_REACH, WATER_AWASH, TOP = 2.1955, -45.438, 2.05
OFFSET = np.array([0.0, -163.0, WATER_AWASH - WATER_REACH])
SCALE, CENTRE = 3.0, (-0.6, 92.9)   # user 2026-12-22: three times as large, a sunken island; heights and texture scale unchanged
STEP, FLOOR = 1.3, -19.5   # grid spacing; lowest point (Reach heights), just under Awash's sea floor
def heights():
    P = pickle.load(open(W / 'sandbar/forge-world-terrain.pkl', 'rb'))
    v = np.unique(np.concatenate([p for p, n in P if n and 'shoreline' in n or n and 'underwater' in n]).round(4), axis=0)
    X, Y = np.meshgrid(np.arange(-48, 48.01, STEP), np.arange(48, 138.01, STEP))
    Z = LinearNDInterpolator(v[:, :2], v[:, 2])(X, Y); N = NearestNDInterpolator(v[:, :2], v[:, 2])(X, Y)
    Z = np.minimum(np.where(np.isnan(Z), N, Z), TOP)
    # ends and outskirts: down to the sea floor with an uneven edge
    wob = 1.6 * np.sin(Y * .23 + 1) + 1.1 * np.sin(Y * .61) + 1.3 * np.sin(X * .31 + 2)
    d = np.maximum(np.maximum(np.abs(X) - 23, np.maximum(73 - Y, Y - 111) - 1) + wob, 0)
    Z = Z - np.where(d < 5, .06 * d * d, 1.5 + .95 * (d - 5))
    return (X - CENTRE[0]) * SCALE + CENTRE[0], (Y - CENTRE[1]) * SCALE + CENTRE[1], np.maximum(Z, FLOOR)
def mesh():
    X, Y, Z = heights(); h, w = X.shape
    gy, gx = np.gradient(Z, STEP * SCALE); nrm = np.dstack([-gx, -gy, np.ones_like(Z)]); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    pos = np.dstack([X, Y, Z]).reshape(-1, 3) + OFFSET; tris = []
    for j in range(h - 1):
        for i in range(w - 1):
            a, b, c, e = j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i
            if Z.reshape(-1)[[a, b, c, e]].max() <= FLOOR + 1e-6: continue   # flat on the sea floor
            tris += [(a, b, c), (a, c, e)] if abs(Z[j, i] - Z[j + 1, i + 1]) < abs(Z[j, i + 1] - Z[j + 1, i]) else [(a, b, e), (b, c, e)]
    used = sorted({k for t in tris for k in t}); new = {k: n for n, k in enumerate(used)}
    return pos[used], nrm.reshape(-1, 3)[used], [tuple(new[k] for k in t) for t in tris]
def level():
    path = W / 'awash.ass'; a = ass_io.read(str(path))
    old = [n for n in a['insts'] if 'awash_sandbar' in n.name]
    if old:   # rebuilt: take the earlier one out (added last)
        a['insts'] = [n for n in a['insts'] if n not in old]; a['objs'].pop(); a['mats'] = [m for m in a['mats'] if 'sandbar' not in m[0]]
    # the leading ' makes it water to H3EK's tool; without it the ocean was an ordinary transparent surface, drawn without
    # covering what lies under it (the island came out dry, with a hard edge; until 2026-12-22)
    a['mats'][5][0] = '"\'fw_forgemap03_ocean"'
    pos, nrm, tris = mesh(); mi = len(a['mats'])
    a['mats'].append(['"awash_sandbar"', '""', ['"BM_FLAGS 0000000000000000000000"', a['mats'][1][2][1]]])
    o = copy.copy(a['objs'][0]); o.pos = pos * 100; o.nrm = nrm; o.col = np.zeros_like(pos); o.infl = [[] for _ in pos]
    o.uvs = [['%.10f\t%.10f\t0.0000000000' % (p[0] / 5, p[1] / 5)] for p in pos]; o.tris = [(mi, *t) for t in tris]
    a['objs'].append(o); n = copy.copy(a['insts'][1]); n.obj = len(a['objs']) - 1; n.name = '"%?awash_sandbar"'
    n.uid = max(x.uid for x in a['insts']) + 1; I = ([0., 0., 0., 1.], [0., 0., 0.], 1.0); n.local = n.pivot = I; n.bones = []
    a['insts'].append(n); ass_io.write(str(path), a)
    print('sandbar', len(pos), 'vertices', len(tris), 'triangles', (pos.min(0)).round(1), (pos.max(0)).round(2))
def material():
    import te
    B = chr(92); D = K / 'data/levels/test/awash/bitmaps'; S = W / 'sandbar'
    # Reach's terrain material multiplies this map up by its detail layers: brightened to about what Forge World shows
    a = np.asarray(Image.open(S / 'forge_halo_beach_sand_diff_00_00.tga').convert('RGB')).astype(np.float32)
    Image.fromarray(np.clip(a * 1.8, 0, 255).astype(np.uint8)).save(D / 'awash_sand.tif')
    v = np.asarray(Image.open(S / 'forge_halo_beach_sand_normal_00_00.tga').convert('RGB')).astype(np.float32) / 127.5 - 1
    z = np.sqrt(np.clip(1 - v[..., 0] ** 2 - v[..., 1] ** 2, 0, 1))
    Image.fromarray(np.clip(np.dstack([v[..., 0], v[..., 1], z]) * 127.5 + 127.5, 0, 255).astype(np.uint8)).save(D / 'awash_sand_zbump.tif')
    r = subprocess.run([str(K / 'tool.exe'), 'bitmaps', B.join(['levels', 'test', 'awash', 'bitmaps'])], cwd=K, capture_output=True, creationflags=0x08000000); print('bitmaps', r.returncode)
    t = B.join(['levels', 'test', 'awash', 'shaders', 'awash_sandbar.shader']); P = 'Struct:render_method[0]/Block:parameters[%d]/bitmap'; bm = B.join(['levels', 'test', 'awash', 'bitmaps']) + B
    # the vista islands' shader (diffuse only, base x blended details): the pieces' rock shader is lit on objects but came out
    # almost black on level geometry, with plenty of baked light on it and with no water in front (2026-12-22)
    dd = B.join(['shaders', 'default_bitmaps', 'bitmaps', 'default_detail.bitmap'])
    names = {'base_map': bm + 'awash_sand.bitmap', 'bump_map': bm + 'awash_sand_zbump.bitmap', 'detail_map': dd, 'detail_map2': dd, 'detail_map3': dd,
             'bump_detail_map': B.join(['shaders', 'default_bitmaps', 'bitmaps', 'default_vector.bitmap'])}
    te.edit([{'op': 'copy', 'from': B.join(['levels', 'test', 'awash', 'shaders', 'fw_forgemap03_islands.shader']), 'to': t, 'overwrite': True},
             {'op': 'dump', 'tag': t, 'out': str(S / 'shader.txt')}])
    rows = [l.split('\t') for l in (S / 'shader.txt').read_text().splitlines() if '/parameter name' in l]
    found = {r[2]: r[0].replace('/parameter name', '/bitmap') for r in rows if r[2] in names}
    assert set(found) == set(names), found
    print(te.edit([{'op': 'set', 'tag': t, 'field': f, 'value': names[n]} for n, f in found.items()])[-80:])
def ocean():
    # Last Resort's ocean values were made for deep water and that map's shore: a mask painted for it (watercolor_texture alpha)
    # -> plain white; waves higher than the island's 0.15 units -> off (the ripples are a separate slope map and stay); opaque
    # within inches -> sand visible through a few units of water (the sea floor is 40 down). The water's own color
    # (blue, green, red bytes) was near black, which turned the shallows black under Awash's dim light -> brighter teal; its sky reflection is
    # scaled by the baked light except for the part under sunspot_cut (0.01) -> .04, else the surface reflects almost no sky.
    import re, struct, te
    B = chr(92); t = B.join(['levels', 'test', 'awash', 'shaders', 'fw_forgemap03_ocean.shader_water']); out = W / 'sandbar/ocean.txt'
    want = {'displacement_range_z': 0.0, 'water_murkiness': .35, 'water_color_pure': '5E5C1C00', 'sunspot_cut': .04, 'bankalpha_infuence_depth': .02, 'globalshape_infuence_depth': .02}
    te.edit([{'op': 'dump', 'tag': t, 'out': str(out)}]); txt = out.read_text(); ops = []
    for i, n in re.findall(r'parameters\[(\d+)\]/parameter name\t\S+\t(\S+)', txt):
        if n not in want: continue
        f = 'Struct:render_method[0]/Block:parameters[%s]/Block:animated parameters[0]/Struct:function[0]/data' % i
        d = re.search(re.escape(f) + r'\t\S+\t(\w+)', txt)[1]; assert d.startswith('0124')
        ops.append({'op': 'set', 'tag': t, 'field': f, 'value': d[:8] + (lambda v: v if isinstance(v, str) else struct.pack('<f', v).hex().upper())(want.pop(n)) + d[16:]})
    assert not want, want
    f = re.search(r'(\S.*parameters\[\d+\])/parameter name\t\S+\twatercolor_texture', txt)[1] + '/bitmap'
    ops.append({'op': 'set', 'tag': t, 'field': f, 'value': B.join(['shaders', 'default_bitmaps', 'bitmaps', 'color_white.bitmap'])})
    print('ocean', te.edit(ops)[-60:])
if __name__ == '__main__':
    if 'ocean' not in sys.argv: material(); level()
    ocean()
