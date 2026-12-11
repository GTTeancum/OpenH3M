"""Group the draws recorded by capture_draws.py (draw-gpu.csv, three frames; the first, partial one is dropped) by what
Halo 3 is drawing, using the map's own shader programs: each draw's pixel-shader fingerprint (xxh3 of the Xenos
program, as the port hashes it) is looked up in the map and shared.map. A program in a render-method pixel shader tag
('pixl') gives the material family (from the template path) and the drawing pass (from the tag's entry-point table);
a global one ('glps', rasterizer\\shaders) is a system pass (lighting, post-processing, sky, etc.).

Usage: group_draws.py <map file> <draw-gpu.csv> [more csv ...]   -> prints per-spot groups, writes <csv>.groups.json"""
import collections, csv, json, sys
from pathlib import Path
import xxhash
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\warlock-conversion\snapshot\tools')
from cache_reader import Cache
BS = chr(92)
SHARED = r'C:\X360\OpenH3M\game\maps\shared.map'
ENTRY = ['default', 'albedo', 'static_default', 'static_per_pixel', 'static_per_vertex', 'static_sh', 'static_prt_ambient',
         'static_prt_linear', 'static_prt_quadratic', 'dynamic_light', 'shadow_generate', 'shadow_apply', 'active_camo',
         'lightmap_debug_mode', 'static_per_vertex_color', 'water_tessellation', 'water_shading', 'dynamic_light_cinematic']
PASS = {'albedo': 'texture pass', 'dynamic_light': 'dynamic light', 'dynamic_light_cinematic': 'dynamic light',
        'shadow_generate': 'shadow', 'shadow_apply': 'shadow', 'active_camo': 'camo', 'water_shading': 'water',
        'water_tessellation': 'water'}
SEE_THROUGH_FAMILIES = {'particle', 'contrail', 'beam', 'light_volume', 'decal'}
FAMILY_OF_GROUP = {'rmsh': 'shader', 'rmhg': 'halogram', 'rmtr': 'terrain', 'rmd ': 'decal', 'rmw ': 'water',
                   'rmfl': 'foliage', 'rmcs': 'custom', 'rmct': 'cortana', 'rmss': 'screen', 'rmbk': 'black', 'prt3': 'particle',
                   'cntl': 'contrail', 'beam': 'beam', 'ltvl': 'light_volume'}
BLEND_SLOT = {'shader': 7, 'halogram': 2}          # position of the blend_mode option in the template name


def programs(path):
    c = Cache(path); out = {}; vout = {}
    # Tags the converter added carry no names. Rebuild a template name for them from the shader that uses the template:
    # its family from the shader's group, its options from the shader's option list (shorts at the block at +16), and
    # the template from its postprocess block (+40, tag reference datum at +12).
    template = {}                                        # rmt2 tag index -> template name
    for index, tag in c.tags.items():
        fam = FAMILY_OF_GROUP.get(tag['group'])
        if not fam: continue
        o = tag['offset']; n, pp = c.u(o + 40), c.u(o + 44)
        if not (n and pp) or not tag['group'].startswith('rm'): continue   # particles etc. embed theirs elsewhere
        t = c.u(c.pointer(pp) + 12) & 0xffff
        if c.name(t): template.setdefault(t, c.name(t)); continue
        k, op = c.u(o + 16), c.u(o + 20)
        opts = [c.unpack('H', c.pointer(op) + 2 * e)[0] for e in range(k)] if k and op else []
        template.setdefault(t, BS.join(('shaders', fam + '_templates', '_' + '_'.join(map(str, opts)))))
    owner = {}                                           # pixl/vtsh tag index -> template name
    for t, name in template.items():
        if t in c.tags and c.tags[t]['group'] == 'rmt2':
            owner.setdefault(c.u(c.tags[t]['offset'] + 12) & 0xffff, name)
            owner.setdefault(c.u(c.tags[t]['offset'] + 28) & 0xffff, name)
    for index, tag in c.tags.items():
        g = tag['group']
        if g not in ('pixl', 'glps', 'vtsh', 'glvs'): continue
        off = tag['offset']; name = c.name(index) or owner.get(index) or ('unnamed' + BS + g)
        prog_off = 20 if g in ('pixl', 'vtsh') else 16
        entry_of = {}
        if g == 'pixl':
            n, p = c.u(off + 4), c.u(off + 8)
            if n and p:
                base = c.pointer(p)
                for e in range(min(n, len(ENTRY))):
                    start, count = c.data[base + 2 * e], c.data[base + 2 * e + 1]
                    for k in range(start, start + count): entry_of.setdefault(k, ENTRY[e])
        for number, program in enumerate(c.block(off + prog_off, 80)):
            pointer = c.u(program + 76)
            if not pointer: continue
            header = c.pointer(pointer); debug = header + (0x368 if g in ('vtsh', 'glvs') else 40)
            info = debug + c.u(debug + 24)
            constants_size, size = c.unpack('II', info)
            start = c.pointer(c.u(header + 16)) + constants_size
            if not (size % 4 == 0 and 0 < size < 65536): continue
            binary = bytes(c.data[start:start + size])
            for payload in (binary, b''.join(binary[i:i + 4][::-1] for i in range(0, size, 4))):
                (vout if g in ('vtsh', 'glvs') else out).setdefault(xxhash.xxh3_64_intdigest(payload), (g, name, entry_of.get(number, 'program %d' % number)))
    c.close(); return out, vout


def label(info, vinfo=None, no_pixel=False):
    if no_pixel:                                       # depth-only draw: no colour written (z prepass or shadow map)
        what = vinfo[1].split(BS)[-1] if vinfo else 'unidentified'
        return ('depth/shadow only (no colour)', what if vinfo and vinfo[0] == 'glvs' else
                (vinfo[1].split(BS)[1] if vinfo and len(vinfo[1].split(BS)) > 1 else what), False)
    if info is None: return ('unidentified', 'unidentified', False)
    g, name, entry = info
    parts = name.split(BS)
    if g == 'glps' or parts[0] == 'rasterizer':
        return ('engine pass', parts[-1], False)
    fam = parts[1].replace('_templates', '') if len(parts) > 1 else name
    opts = parts[-1].strip('_').split('_')
    see = fam in SEE_THROUGH_FAMILIES
    if fam in BLEND_SLOT and len(opts) > BLEND_SLOT[fam]:
        see = opts[BLEND_SLOT[fam]] != '0'
    pas = PASS.get(entry, 'lighting pass' if entry.startswith('static') else entry)
    return (fam + (' (see-through)' if see else ''), pas, see)


def main():
    table, vtable = programs(sys.argv[1])           # shared.map holds no tags on the 360 (resource pages only)
    for f in sys.argv[2:]:
        lines = Path(f).read_text().splitlines()
        assert any(l.startswith('# capture_complete=1') and 'capacity_hit=0' in l for l in lines), f + ': capture not complete'
        rows = list(csv.DictReader(l for l in lines if not l.startswith('#')))
        frames = sorted({int(r['frame']) for r in rows}); keep = frames[1:]
        rows = [r for r in rows if int(r['frame']) in keep]; nf = len(keep)
        groups = collections.defaultdict(lambda: [0, 0, 0.0]); unknown = collections.Counter()
        for r in rows:
            info = table.get(int(r['shader'])); vinfo = vtable.get(int(r['vertex_shader']))
            fam, pas, see = label(info, vinfo, r['shader'] == '0')
            if r['shader'] == '0':     # the port's vertex hashes do not match the tags; sort colour-less draws by size:
                fam, pas = ('engine housekeeping (no colour)', 'clears/masks') if int(r['index_count']) <= 6 else                            ('shadow map drawing (no colour)', 'shadow generate')
            if fam == 'unidentified' or pas == 'unidentified': unknown[r['shader']] += 1
            g = groups[(fam, pas)]; g[0] += 1; g[1] += int(r['index_count']); g[2] += max(float(r['milliseconds']), 0)
        tot = [sum(v[0] for v in groups.values()) / nf, sum(v[1] for v in groups.values()) / nf / 3,
               sum(v[2] for v in groups.values()) / nf]
        res = dict(frames=keep, draws_per_frame=round(tot[0]), triangles_per_frame=round(tot[1]),
                   unidentified_draws_per_frame=round(sum(unknown.values()) / nf),
                   groups=sorted([dict(family=k[0], pass_=k[1], draws=round(v[0] / nf), triangles=round(v[1] / nf / 3),
                                       gpu_ms=round(v[2] / nf, 3)) for k, v in groups.items()], key=lambda d: -d['draws']))
        Path(f + '.groups.json').write_text(json.dumps(res, indent=1))
        print(f'== {f}: {res["draws_per_frame"]} draws, {res["triangles_per_frame"]} triangles per frame, '
              f'{res["unidentified_draws_per_frame"]} unidentified')
        for d in res['groups'][:25]:
            print(f'  {d["draws"]:5d} draws {d["triangles"]:8d} tris {d["gpu_ms"]:7.2f} ms  {d["family"]} / {d["pass_"]}')


if __name__ == '__main__':
    main()
