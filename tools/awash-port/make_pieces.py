"""H2A natural Forge pieces (rocks, terrain, trees) as Halo 3 Forge objects, official tools only. Generalises make_hill.py.
Input: export_object.py output per piece (.local\\awash\\objects\\<name>.json, JMS in data\\levels\\test\\awash\\objects\\<name>),
material inventory (material_inventory.py -> .local\\awash\\materials.json).
  textures  one shared set, levels\\test\\awash\\objects\\shared\\bitmaps (H2A `tool export-bitmap-tga`, reduced to 512;
            normal maps rebuilt to three channels and named _zbump; terrain blend maps with alpha 0 so layer 3 is off)
  shaders   per piece folder (the tool only looks there), copies of stock Halo 3 shaders:
            terrain (srf_pbr_ca_terrain_macrocolor) <- Last Resort beach_rock_rough.shader as two-layer blend (see shader_ops):
                     H2A macro colour + layer mix as base, the two main ground layers as tiled details; third layer dropped
            colour maps re-encoded to gamma (the TGA export is linear; h2a_tex.py)
            foliage (srf_foliage_clip)               <- Valhalla riverworld_tree_leafa.shader_foliage: colour + alpha test
            grid (srf_ca_boundary_noscale, fw_grid)  <- Sandbox sandbox_grid.shader_halogram: Forge World grid alpha as glow mask
            other (rock, bark, blinn)                <- Last Resort beach_rock_rough.shader: colour + normal map, H2A colour
                     tiling; H2A's up-facing moss layer and grime/AO maps have no slot (dropped)
  objects   tool render (final, with PRT) / collision / physics (fixed body); model + crate copied from stock Sandbox
            sand_block_flat, crate bounding radius from the render model
AWASH_SCENERY=<name,...> (Impacted, 2026-12-12: its asteroids and mining facility placed in the map, not on the Forge menu):
those pieces become a scenery tag (copy of stock Isolation's isolation_collision_walls.scenery, model and bounding radius
set, lit as a dynamic object like the Forge pieces so no lightmap rebake is needed) instead of a crate; a crate or physics
model left from an earlier build of the same piece is deleted. AWASH_NO_PRT=<name,...>: render without PRT (see below).
Usage: make_pieces.py [name ...]   (default: every piece in .local\\awash\\pieces.txt)"""
import json, os, subprocess, sys
from pathlib import Path
import numpy as np
import io
from PIL import Image
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\.local\tombstone\tagedit')
import te
import h2a_tex, slate
B = chr(92); wp = lambda *p: B.join(p)
R = Path(r'C:\Programming\GitHub\OpenH3M'); K = R / '.local/h3ek-source'
# source kit (AWASH_KIT, see export_object.py) and its exported textures
H2 = Path(os.environ.get('AWASH_KIT', str(R / '.local/h2a/kit'))); TEX = R / '.local/h2a/tex' if H2.name == 'kit' else H2.parent / 'tex'
# AWASH_WORK / AWASH_LEVEL: another level built through this route (Impact, 2026-12-04: .local\\impact, impact)
W = Path(os.environ.get('AWASH_WORK', str(R / '.local/awash'))); INV = json.loads((W / 'materials.json').read_text())
LEVEL = os.environ.get('AWASH_LEVEL', 'awash')
CURVES = json.loads((W / 'bitmap-curves.json').read_text()) if (W / 'bitmap-curves.json').exists() else {}
OBJ = wp('levels', 'test', LEVEL, 'objects'); SHB = wp(OBJ, 'shared', 'bitmaps')
DSHB = K / 'data' / 'levels' / 'test' / LEVEL / 'objects' / 'shared' / 'bitmaps'; DSHB.mkdir(parents=True, exist_ok=True)
SIZE = 512
env = dict(os.environ); env['TEMP'] = env['TMP'] = str(K / 'temp')
def tool(*a, log):
    r = subprocess.run([str(K / 'tool.exe'), *a], cwd=K, env=env, stdin=subprocess.DEVNULL, capture_output=True, creationflags=0x08000000)
    out = (r.stdout + r.stderr).decode('latin-1'); (W / 'pieces-logs').mkdir(exist_ok=True); (W / 'pieces-logs' / (log + '.log')).write_text(out)
    errs = [l.strip()[:150] for l in out.splitlines() if ('ERROR' in l or 'FATAL' in l) and 'open edge' not in l and 'degenerate' not in l]
    return r.returncode, errs
def dds_image(path):
    """A kit DDS export as a PIL image. sRGB-tagged DX10 formats are read as their plain twins (same bytes): Pillow lacks
    some of them (B8G8R8A8_UNORM_SRGB, 91), and the bytes are wanted as stored, gamma-encoded."""
    d = bytearray(Path(path).read_bytes())
    if d[84:88] == b'DX10':
        f = int.from_bytes(d[128:132], 'little'); f = {29: 28, 72: 71, 75: 74, 78: 77, 91: 87, 93: 88, 99: 98}.get(f, f)
        d[128:132] = f.to_bytes(4, 'little')
        if f in (87, 88):   # B8G8R8A8 / B8G8R8X8, uncompressed: first mip level straight after the 148-byte header
            h, w = int.from_bytes(d[12:16], 'little'), int.from_bytes(d[16:20], 'little')
            return Image.frombytes('RGBA', (w, h), bytes(d[148:148 + w * h * 4]), 'raw', 'BGRA')
    return Image.open(io.BytesIO(bytes(d)))
names = sys.argv[1:] or [l.split(';')[2] for l in (W / 'pieces.txt').read_text().splitlines() if l.strip()]
pieces = {n: json.loads((W / 'objects' / (n + '.json')).read_text()) for n in names}
mats = sorted({m for p in pieces.values() for m in p['materials'] if not m.endswith('_unshaded')})
# fi_invalid: a material missing from the Halo 4 kit, 6 triangles on the Forge Island tower: shown as the plain panel
for m in mats:
    if m == 'fi_invalid' and INV.get('fi_unsc_c_bigpanel'): INV[m] = INV['fi_unsc_c_bigpanel']
    # invalid (Impact's pieces: the kit's placeholder material, no maps): the plain panel likewise
    if m == 'invalid' and INV.get('fw_unsc_c_bigpanel'): INV[m] = INV['fw_unsc_c_bigpanel']
    # fi_unsc_lightfixtures (not in the Forge Island folder of the kit): Forge Island's own light-fixture material
    if m == 'fi_unsc_lightfixtures' and INV.get('fi_unsc_c_lightfixtures'): INV[m] = INV['fi_unsc_c_lightfixtures']
    # fw_unsc_c_tiles06 (Halo 4 Warhouse's copy, used by one Forge Island piece): Forge Island's own fi_unsc_c_tiles06
    if m.startswith('fw_unsc_c_') and m not in INV and INV.get('fi' + m[2:]): INV[m] = INV['fi' + m[2:]]
    # Halo 4 layered ground materials (Impact's asteroid terrain: srf_ca_layered_*_height_*, 2026-12-11) blend two or three
    # layers by a control map; the rock template takes one colour + normal map, so their main layer (layer 0, Impact's
    # rock01) with its own tiling is used, as Impact's rock pieces keep only their rock layer. Their own color_map / normal_map
    # (Redoubt's cliff wall at tiling 1, the steep-face layer; the terrain's UVs span the whole asteroid, so it would stretch
    # across it) gives way to layer 0
    if m in INV and INV[m].get('shader', '').startswith('srf_ca_layered_three') and 'layer0_comap' in INV[m].get('maps', {}):
        mp = INV[m]['maps']
        if 'layer0_comap' in mp: mp['color_map'] = mp['layer0_comap']
        if 'layer0_nmmap' in mp: mp['normal_map'] = mp['layer0_nmmap']
missing =[m for m in mats if m not in INV or INV[m].get('missing')]
if missing: raise SystemExit('materials not inventoried: ' + ', '.join(missing))
def kind(m):
    s = INV[m]['shader']
    # Halo 4 Forge Island materials (srf_fi_*): cut-out grates (clip) and alpha decals (falpha) take the alpha-tested foliage
    # template; the rest (lambert/blinn, reflection, colour-change) the rock template with colour + normal map
    # Halo 4 holograms and light shafts (Impact's console screens and core: srf_ca_hologram, srf_constant_lightshafts) glow:
    # 'glow', the glowing grid's template with the material's colour map as the mask
    return ('terrain' if 'terrain' in s else 'foliage' if ('foliage' in s or '_clip' in s or 'falpha' in s) else
            'grid' if 'boundary' in s else 'glow' if ('hologram' in s or 'lightshafts' in s) else 'rock')
# textures each material needs: (H2A parameter -> role)
ROLES = {'terrain': {'layer0_comap': 'c', 'layer1_comap': 'c', 'layer2_comap': 'c', 'layer_0_normal_map': 'n', 'layer_1_normal_map': 'n',
                     'layer_2_normal_map': 'n', 'blend_map': 'b', 'macro_comap': 'c', 'macro_normal_map': 'n'},
         'foliage': {'color_map': 'a'}, 'rock': {'color_map': 'c', 'normal_map': 'n'},
         # H2A's Forge grid (fw_grid, srf_ca_boundary_noscale): Forge World's grid texture as the mask of a glowing overlay
         # with animated noise (H2A's own mp_koth bitmaps). Here stock Halo 3 Sandbox's glowing grid shader
         # (sandbox_grid.shader_halogram: plasma self-illumination, blue) with Forge World's grid alpha as its mask
         # (user 2026-12-02: "Reach's glows blue"); the texture keeps its alpha
         'grid': {'overlay_detail_map': 'a'}, 'glow': {'color_map': 'a'}}
stem = lambda b: b.split('\\')[-1]
need = {}
for m in mats:
    for prm, role in ROLES[kind(m)].items():
        if prm in INV[m]['maps']: need[stem(INV[m]['maps'][prm]['bitmap'])] = (INV[m]['maps'][prm]['bitmap'], role)
todo = [b for s, (b, _) in need.items() if not (TEX / (s + '_00_00.tga')).exists()]
for b in todo:
    subprocess.run([str(H2 / 'tool.exe'), 'export-bitmap-tga', b, str(TEX) + B], cwd=H2, capture_output=True, timeout=600)
# AWASH_KEEP_TEXTURES=1: the shared textures are already built (more pieces of a finished set): leave them alone
KEEP_TEX = os.environ.get('AWASH_KEEP_TEXTURES') == '1'
made = 0
for s, (b, role) in ({} if KEEP_TEX else need).items():
    out = DSHB / (s + ('_zbump' if role == 'n' else '') + '.tif')
    src = TEX / (s + '_00_00.tga')
    if not src.exists(): print('texture missing in the kit:', b); continue
    if role in 'ca' and H2.name == 'kit':   # H2A colour: undo the TGA export's linear decode (h2a_tex.py); foliage keeps its alpha
        h2a_tex.colour(src, SIZE, keep_alpha=role == 'a').save(out); made += 1; continue
    # Halo 4 kit: its TGA export equals the stored data for bitmaps stored linear (fw_unsc_c_bigpanel_diffuse: TGA and raw
    # DDS both median 125, 2026-12-02), so those are used as exported (re-encoding them made Forge Island's panels washed-out
    # beige). Bitmaps stored gamma-encoded ("xRGB", H4's older props and Impact's rocks) the TGA export decodes to linear
    # (container_diff: stored median 26, TGA 3 = 255 x (26/255)^2.2; 2026-12-04, Impact's near-black props), so their raw
    # stored data is taken instead (`tool export-bitmap-dds`; no 8-bit linear round trip). Curves: bitmap-curves.json
    # (impact-port materials.py).
    if role in 'ca' and CURVES.get(b, 'linear') != 'linear':
        dds = TEX / 'dds' / (s + '_00_00.dds')
        (TEX / 'dds').mkdir(exist_ok=True)
        if not dds.exists():
            subprocess.run([str(H2 / 'tool.exe'), 'export-bitmap-dds', b, str(TEX / 'dds') + B], cwd=H2, capture_output=True, timeout=600)
        im = dds_image(dds).convert('RGBA' if role == 'a' else 'RGB')
        if max(im.size) > SIZE:
            f = SIZE / max(im.size); im = im.resize((max(4, int(im.size[0] * f)), max(4, int(im.size[1] * f))), Image.LANCZOS)
        im.save(out); made += 1; continue
    if role == 'c': im = Image.open(src).convert('RGB')
    if role != 'c': im = Image.open(src).convert('RGBA')
    a = np.asarray(im)
    if role == 'n':
        v = a.astype(np.float32) / 127.5 - 1; z = np.sqrt(np.clip(1 - v[..., 0] ** 2 - v[..., 1] ** 2, 0, 1))
        im = Image.fromarray(np.clip(np.dstack([v[..., 0], v[..., 1], z]) * 127.5 + 127.5, 0, 255).astype(np.uint8), 'RGB')
    elif role == 'b':
        continue   # used only through the terrain base maps below
    if max(im.size) > SIZE:
        f = SIZE / max(im.size); im = im.resize((max(4, int(im.size[0] * f)), max(4, int(im.size[1] * f))), Image.LANCZOS)
    im.save(out); made += 1
def bm(prm, m):
    e = INV[m]['maps'].get(prm)
    if not e: return None
    s = stem(e['bitmap']) + ('_zbump' if ROLES[kind(m)].get(prm) == 'n' else '')
    return wp(SHB, s + '.bitmap') if (DSHB / (s + '.tif')).exists() else None
# terrain: main ground layer per material (largest mean weight in H2A's blend map: layer 0, then -> 1 by red, -> 2 by green)
MAIN = {}
for m in mats:
    if kind(m) != 'terrain' or 'blend_map' not in INV[m]['maps']: continue
    f = np.asarray(Image.open(TEX / (stem(INV[m]['maps']['blend_map']['bitmap']) + '_00_00.tga')).convert('RGBA')).astype(np.float32) / 255
    r, g = f[..., 0], f[..., 1]; w = [((1 - r) * (1 - g)).mean(), (r * (1 - g)).mean(), g.mean()]
    order = sorted(range(3), key=lambda i: -w[i]); MAIN[m] = next((i for i in order if bm(f'layer{i}_comap', m)), order[0])
    print(m, 'layer weights', [round(float(x), 2) for x in w], 'main layer', MAIN[m])
# terrain: Halo 3's two-layer blend (detail_blend: 4.59 x base.rgb x lerp(detail, detail2, base.a), H2A's own formula with
# two of its three layers). The two layers with the largest mean weight are kept (about 80% of each piece's mix); the
# base map is H2A's macro colour with the mix between them in its alpha (blend and macro share one UV layout)
PAIR = {}
for m in mats:
    if kind(m) != 'terrain' or 'blend_map' not in INV[m]['maps'] or 'macro_comap' not in INV[m]['maps']: continue
    f = np.asarray(Image.open(TEX / (stem(INV[m]['maps']['blend_map']['bitmap']) + '_00_00.tga')).convert('RGBA')).astype(np.float32) / 255
    r, g = f[..., 0], f[..., 1]; w = np.stack([(1 - r) * (1 - g), r * (1 - g), g], -1)
    have = [i for i in np.argsort(-w.mean((0, 1))) if bm(f'layer{i}_comap', m)]
    if len(have) < 2: continue
    a, b = int(have[0]), int(have[1]); PAIR[m] = (a, b)
    base = h2a_tex.colour(TEX / (stem(INV[m]['maps']['macro_comap']['bitmap']) + '_00_00.tga'), SIZE)
    mix = w[..., b] / np.maximum(w[..., a] + w[..., b], 1e-4)
    mix = np.where(w[..., a] + w[..., b] < 1e-3, 0.5, mix)
    alpha = Image.fromarray((np.clip(mix, 0, 1) * 255 + 0.5).astype(np.uint8), 'L').resize(base.size, Image.LANCZOS)
    rgba = base.convert('RGBA'); rgba.putalpha(alpha)
    rgba.save(DSHB / (stem(INV[m]['maps']['macro_comap']['bitmap']) + '_mix.tif')); made += 1
    print(m, 'blend layers', a, b, 'kept share %.0f%%' % (100 * (w[..., a] + w[..., b]).mean() / w.sum(-1).mean()))
# UNSC building panels in Impact's slate gray (slate.py); decals keep their own colours
for s, (b, role) in ({} if KEEP_TEX else need).items():
    out = DSHB / (s + '.tif')
    if role in 'ca' and slate.applies(s) and 'decals' not in s and out.exists(): im = Image.open(out); im.load(); slate.slate(im, s).save(out)
if made: print('bitmaps', made, tool('bitmaps', SHB, log='bitmaps'))
P = 'Struct:render_method[0]/Block:parameters[%d]/'
def tile(tag, i, scale):
    f = np.float32(scale).tobytes().hex()
    return [{'op': 'clear', 'tag': tag, 'block': P % i + 'Block:animated parameters'},
            {'op': 'add', 'tag': tag, 'block': P % i + 'Block:animated parameters', 'count': 1},
            {'op': 'set', 'tag': tag, 'field': P % i + 'Block:animated parameters[0]/type', 'value': '2'},
            {'op': 'set', 'tag': tag, 'field': P % i + 'Block:animated parameters[0]/Struct:function[0]/data',
             'value': '01240000' + f + '0000803f00000000000000006f12833a6f12033b00000000'}]
def shader_ops(m, folder):
    k = kind(m); ops = []
    if k == 'terrain':
        # Halo 3's terrain shader (.shader_terrain) and Last Resort's diffuse-only terrain_islands (three_detail_blend) render
        # these movable pieces black (v10-v11, 2026-12-02): their templates come from level-only stock uses. The rock material
        # (beach_rock_rough), switched to the option set of a stock object that blends two details (Ghost Town's
        # wooden_door.shader: detail_blend, detail bump, specular mask from diffuse, material model 2) so its template is
        # one the original disc compiled for objects. Base = H2A macro colour + layer mix (alpha), detail / detail_map2 = the
        # two main ground layers (H2A tiling), bump = macro normal + the main layer's normal. The third layer is dropped.
        for old in (K / 'tags' / folder.replace(B, '/') / 'shaders').glob(m + '.shader_terrain'): old.unlink()
        t = wp(folder, 'shaders', m + '.shader'); a, b = PAIR.get(m, (MAIN.get(m, 0), MAIN.get(m, 0)))
        O = 'Struct:render_method[0]/Block:options[%d]/short'
        ops += [{'op': 'copy', 'from': wp('levels', 'multi', 'zanzibar', 'shaders', 'beach_rock_rough.shader'), 'to': t, 'overwrite': True},
                {'op': 'set', 'tag': t, 'field': O % 0, 'value': '1'}, {'op': 'set', 'tag': t, 'field': O % 3, 'value': '1'},
                {'op': 'add', 'tag': t, 'block': 'Struct:render_method[0]/Block:parameters', 'count': 1},
                {'op': 'set', 'tag': t, 'field': P % 18 + 'parameter name', 'value': 'detail_map2'},
                {'op': 'set', 'tag': t, 'field': P % 18 + 'parameter type', 'value': '0'},
                {'op': 'set', 'tag': t, 'field': P % 18 + 'bitmap flags', 'value': '1'},
                {'op': 'set', 'tag': t, 'field': P % 18 + 'bitmap filter mode', 'value': '4'}]
        mixbm = wp(SHB, stem(INV[m]['maps']['macro_comap']['bitmap']) + '_mix.bitmap') if m in PAIR else bm('macro_comap', m)
        if mixbm: ops.append({'op': 'set', 'tag': t, 'field': P % 0 + 'bitmap', 'value': mixbm})
        for i, prm in ((12, f'layer{a}_comap'), (18, f'layer{b}_comap'), (1, 'macro_normal_map'), (2, f'layer_{a}_normal_map')):
            v = bm(prm, m)
            if v:
                ops.append({'op': 'set', 'tag': t, 'field': P % i + 'bitmap', 'value': v})
                ops += tile(t, i, INV[m]['maps'][prm]['scale'])
    elif k in ('grid', 'glow'):
        for old in (K / 'tags' / folder.replace(B, '/') / 'shaders').glob(m + '.shader'): old.unlink()
        t = wp(folder, 'shaders', m + '.shader_halogram'); v = bm('overlay_detail_map' if k == 'grid' else 'color_map', m)
        ops.append({'op': 'copy', 'from': wp('objects', 'levels', 'dlc', 'sandbox', 'shaders', 'sandbox_grid.shader_halogram'), 'to': t, 'overwrite': True})
        if v:   # 14 alpha_mask_map (where the glow shows; Sandbox's own has no tiling), 0 self_illum_map (unused by plasma)
            ops += [{'op': 'set', 'tag': t, 'field': P % 14 + 'bitmap', 'value': v}, {'op': 'set', 'tag': t, 'field': P % 0 + 'bitmap', 'value': v},
                    {'op': 'clear', 'tag': t, 'block': P % 0 + 'Block:animated parameters'}]
    elif k == 'foliage':
        t = wp(folder, 'shaders', m + '.shader_foliage')
        ops.append({'op': 'copy', 'from': wp('levels', 'multi', 'riverworld', 'shaders', 'riverworld_tree_leafa.shader_foliage'), 'to': t, 'overwrite': True})
        v = bm('color_map', m)
        if v: ops += [{'op': 'set', 'tag': t, 'field': P % 0 + 'bitmap', 'value': v}, {'op': 'set', 'tag': t, 'field': P % 2 + 'bitmap', 'value': v}]
    elif 'glass_frosted' in m and 'window' in stem(folder):
        # windows are seen through (user 2026-12-22: the Coliseum window was "not transparent"; plain clear glass was "invisible"):
        # Forge World's own pane (window_glass.py) on Sandtrap's Elephant glass, alpha blended so its blue shows on white walls too
        # (additive glass, as the Warthog's, disappears there). One picture spans 4 units on every window: the pieces' own UV
        # densities differ (units per repeat measured from the JMS files)
        t = wp(folder, 'shaders', m + '.shader'); n = stem(folder)
        span = {'fi_arena_window': 1.193, 'fi_arena_window_fw': 1.193, 'fi_wall_2x2_window': 1.510, 'fi_wall_2x1_window': .558}[n]
        ops += [{'op': 'copy', 'from': wp('objects', 'levels', 'multi', 'shrine', 'shaders', 'beh_glass.shader'), 'to': t, 'overwrite': True},
                {'op': 'set', 'tag': t, 'field': P % 1 + 'parameter name', 'value': 'base_map'},   # fails loudly if the stock order differs
                {'op': 'set', 'tag': t, 'field': P % 1 + 'bitmap', 'value': wp(OBJ, 'window_glass', 'bitmaps', 'reach_forge_window_glass.bitmap')},
                {'op': 'set', 'tag': t, 'field': P % 15 + 'parameter name', 'value': 'albedo_color'},
                {'op': 'set', 'tag': t, 'field': P % 15 + 'Block:animated parameters[0]/Struct:function[0]/data',
                 'value': '012400000000803f0000803f00000000000000006f12833a6f12033b00000000'}] + tile(t, 1, span / 4)
    else:
        t = wp(folder, 'shaders', m + '.shader')
        ops.append({'op': 'copy', 'from': wp('levels', 'multi', 'zanzibar', 'shaders', 'beach_rock_rough.shader'), 'to': t, 'overwrite': True})
        # the stock rock's detail colour map (another rock) would multiply H2A's colour: neutral default detail instead
        ops.append({'op': 'set', 'tag': t, 'field': P % 12 + 'bitmap', 'value': wp('shaders', 'default_bitmaps', 'bitmaps', 'default_detail.bitmap')})
        if H2.name != 'kit':   # Halo 4 pieces (Forge Island's srf_fi_*, Impact's srf_*): flat bump detail (the stock rock's tiled
            # rock_cliff_smooth_bump stamped a stone pattern onto every panel, v22-v23)
            ops.append({'op': 'set', 'tag': t, 'field': P % 2 + 'bitmap', 'value': wp('shaders', 'default_bitmaps', 'bitmaps', 'default_vector.bitmap')})
        if 'glass_frosted' in m:   # its normal map is not in the kit: flat, not the stock rock's surface
            ops.append({'op': 'set', 'tag': t, 'field': P % 1 + 'bitmap', 'value': wp('shaders', 'default_bitmaps', 'bitmaps', 'default_vector.bitmap')})
        for i, prm in ((0, 'color_map'), (1, 'normal_map')):
            v = bm(prm, m)
            if v:
                ops.append({'op': 'set', 'tag': t, 'field': P % i + 'bitmap', 'value': v})
                if abs(INV[m]['maps'][prm]['scale'] - 1) > 1e-6: ops += tile(t, i, INV[m]['maps'][prm]['scale'])
    return ops
SB = wp('objects', 'levels', 'dlc', 'sandbox', 'sand_block_flat', 'sand_block_flat')
SCEN = wp('objects', 'levels', 'multi', 'isolation', 'isolation_collision_walls', 'isolation_collision_walls.scenery')
SCENERY = set(filter(None, os.environ.get('AWASH_SCENERY', '').split(',')))
# AWASH_NO_PRT=<name,...>: rendered 'draft' (no PRT shadowing). 2026-12-12: Impact's mining facility (111,000 triangles,
# 227 joined pieces) stopped the tool in 'final' with an assertion in its PRT step (compute_prt.cpp #492); pieces lit as
# dynamic objects draw without PRT
NO_PRT = set(filter(None, os.environ.get('AWASH_NO_PRT', '').split(',')))
report = {}
for n, p in pieces.items():
    folder = wp(OBJ, n)
    te.edit([op for m in p['materials'] if not m.endswith('_unshaded') for op in shader_ops(m, folder)])
    if os.environ.get('AWASH_SHADERS_ONLY') == '1': print(n, 'shaders only'); continue   # the finished piece keeps its models
    res = {s: tool(s, folder, *(['draft' if n in NO_PRT else 'final'] if s == 'render' else []), log=f'{n}-{s}') for s in ['render'] + [s for s in ('collision', 'physics') if s in p['written']]}
    # Halo 3's tool refuses some H2A physics sets ("couldn't add N planes for polyhedron", cliffs and flats): those pieces
    # keep collision only (players and shots collide; vehicles may not)
    if 'physics' in res and any("couldn't add" in e for e in res['physics'][1]):
        for t in (K / 'tags' / folder.replace(B, '/')).glob('*.physics_model'): t.unlink()
        res.pop('physics'); p['physics_skipped'] = 'Halo 3 tool refused the H2A physics set'
    # Forge pieces hold still: the tool gives H2A's physics a free-moving body ('box'), so they fell (v16: the grid dropped
    # into the sea with the player on it). Fixed, as stock Sandbox's sand_block_flat.physics_model
    if 'physics' in res:
        te.edit([{'op': 'set', 'tag': wp(folder, n + '.physics_model'), 'field': 'Block:rigid bodies[0]/motion type', 'value': '5'}])
    if 'physics' not in res:   # none wanted (or refused): no stale physics model from an earlier build
        for t in (K / 'tags' / folder.replace(B, '/')).glob('*.physics_model'): t.unlink()
    mo, cr = wp(folder, n + '.model'), wp(folder, n + ('.scenery' if n in SCENERY else '.crate'))
    if n in SCENERY:
        for t in (K / 'tags' / folder.replace(B, '/')).glob(n + '.crate'): t.unlink()
    ops = [{'op': 'copy', 'from': SB + '.model', 'to': mo, 'overwrite': True},
           {'op': 'set', 'tag': mo, 'field': 'render model', 'value': wp(folder, n + '.render_model')},
           {'op': 'set', 'tag': mo, 'field': 'collision model', 'value': wp(folder, n + '.collision_model') if 'collision' in res else ''},
           {'op': 'set', 'tag': mo, 'field': 'physics_model', 'value': wp(folder, n + '.physics_model') if 'physics' in res else ''},
           {'op': 'copy', 'from': SCEN if n in SCENERY else SB + '.crate', 'to': cr, 'overwrite': True},
           {'op': 'set', 'tag': cr, 'field': 'Struct:object[0]/model', 'value': mo}]
    if n in SCENERY:
        ops += [{'op': 'set', 'tag': cr, 'field': 'Struct:object[0]/bounding offset', 'value': '0,0,0'},
                {'op': 'set', 'tag': cr, 'field': 'lightmapping policy', 'value': '2'}]
    # The crate's bounding radius (copied as 0 from sand_block_flat) is what Halo 3 culls the object by: at 0 the 35-unit
    # grid vanished whenever its centre left the screen (v17). Set from the render model's bounds: farthest corner from the origin
    dump = W / 'temp' / (n + '_rm_bounds.txt')
    te.edit([{'op': 'dump', 'tag': wp(folder, n + '.render_model'), 'out': str(dump)}])
    pb = {}
    for line in dump.read_text(encoding='utf-8').splitlines():
        if 'compression info[0]/position bounds ' in line: pb[line.split('	')[0][-1]] = [float(v) for v in line.split('	')[2].split(',')]
    dump.unlink()
    if len(pb) == 2:
        (x0, x1, y0), (y1, z0, z1) = pb['0'], pb['1']
        radius = max((x * x + y * y + z * z) ** 0.5 for x in (x0, x1) for y in (y0, y1) for z in (z0, z1))
        ops.append({'op': 'set', 'tag': cr, 'field': 'Struct:object[0]/bounding radius', 'value': '%.3f' % radius})
        p['bounding_radius'] = round(radius, 3)
        # the model's own bounding sphere (2026-12-11, fix_model_radius.py): the copied sand_block_flat one (radius 0.752)
        # made the tool fade every piece out 60 units away (disappear distance 80 x this radius when the model's is 0)
        cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
        ops += [{'op': 'set', 'tag': mo, 'field': 'Block:model object data[0]/offset', 'value': '%.4f,%.4f,%.4f' % (cx, cy, cz)},
                {'op': 'set', 'tag': mo, 'field': 'Block:model object data[0]/radius',
                 'value': '%.4f' % (((x1 - x0) ** 2 + (y1 - y0) ** 2 + (z1 - z0) ** 2) ** 0.5 / 2)}]
    te.edit(ops)
    ok = all((K / 'tags' / folder.replace(B, '/') / (n + '.' + s + '_model')).exists() for s in res)
    report[n] = dict(ok=ok, physics='physics' in res, errors={s: e for s, (rc, e) in res.items() if e}, render_tris=p['polygons'].get('render_after_decimate'),
                     collision=p['polygons'].get('_connected_geometry_mesh_type_collision', 0))
    print(n, 'ok' if ok else 'FAILED', report[n]['render_tris'], report[n]['errors'] or '', flush=True)
old = json.loads((W / 'pieces-report.json').read_text()) if (W / 'pieces-report.json').exists() else {}
(W / 'pieces-report.json').write_text(json.dumps({**old, **report}, indent=1))   # pieces built earlier keep their entries
