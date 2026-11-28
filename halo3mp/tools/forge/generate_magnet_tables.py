"""Generate Spartan's per-piece magnet tables from the clean-room spec.

Input : tools/h4-forge/spec/06-magnet-placement-rules.md, section 7 (each magnet
        described as a feature of our own piece, in our coordinates).
Output: halo3mp/src/forge/forge_magnets.cpp (code tables; no data file).
Rows the parser cannot place unambiguously are reported and must be authored
by hand in OVERRIDES below.

Usage: python generate_magnet_tables.py <06-magnet-placement-rules.md> <forge_magnets.cpp> [palettes.json]

Tables are bound to the pieces in the installed maps by name: palettes.json
(from extract_palettes.py) lists each map's Forge palette, piece name ->
object definition. Spec pieces absent from a map stay in the source unbound.
"""
import json
import math
import re
import sys

SPEC, OUT = sys.argv[1], sys.argv[2]
PALETTES = sys.argv[3] if len(sys.argv) > 3 else None
MAPS = {'Gulch': 1730, 'Cove': 1731}
# Void (1755): its pieces are Reach Forge World objects under their own object names. A spec table is bound to a
# Void piece when the names match (pieces shared with Gulch/Cove) or through VOID_NAMES below (Void object name ->
# spec name; user 2026-11-28 "write magnets for the remaining pieces"). Every bound piece's model bounds were
# checked against the spec's "Our bounds" (all within 0.01).
VOID = 1755
VOID_NAMES = {
    'ff_large_brace': 'Brace, Large', 'ff_plat_1x1_flat': 'Block, 1x1, Flat', 'ff_plat_1x1_short': 'Block, 1x1, Short',
    'ff_plat_1x1_tall': 'Block, 1x1 Tall', 'ff_plat_1x1_tall_thin': 'Block, 1x1, Tall and Thin',
    'ff_plat_1x2': 'Block, 1x2', 'ff_plat_1x4': 'Block, 1x4', 'ff_plat_2x1_flat': 'Block, 2x1, Flat',
    'ff_plat_2x2': 'Block, 2x2', 'ff_plat_2x2_45': 'Corner, 45 Degrees', 'ff_plat_2x2_corner': 'Corner, 2x2',
    'ff_plat_2x2_flat': 'Block, 2x2, Flat', 'ff_plat_2x2_short': 'Block 2x2, Short', 'ff_plat_2x2_tall': 'Block, 2x2, Tall',
    'ff_plat_2x3': 'Block, 2x3', 'ff_plat_2x4': 'Block, 2x4', 'ff_plat_3x1_flat': 'Block, 3x1, Flat',
    'ff_plat_3x3': 'Block, 3x3', 'ff_plat_3x3_flat': 'Block, 3x3, Flat', 'ff_plat_3x3_short': 'Block, 3x3, Short',
    'ff_plat_3x4': 'Block, 3x4', 'ff_plat_4x4': 'Block, 4x4', 'ff_plat_4x4_corner': 'Corner, 4x4',
    'ff_plat_4x4_flat': 'Block, 4x4, Flat', 'ff_plat_4x4_tall': 'Block, 4x4, Tall', 'ff_plat_4x6': 'Landing Pad',
    'ff_plat_5x1_flat': 'Block, 5x1, Short',   # Void's "Block 5x1, Flat": same bounds as the spec piece
    'ff_plat_y_cross': 'Platform, Y', 'ff_plat_y_cross_large': 'Platform, Y, Large', 'ff_pyramid': 'Pyramid',
    'ff_race_stunt_ramp': 'Ramp, Stunt', 'ff_railing_1': 'Railing, Small', 'ff_railing_2': 'Railing, Medium',
    'ff_railing_3': 'Railing, Long', 'ff_ramp_1x2': 'Ramp, 1x2', 'ff_ramp_1x2_shallow': 'Ramp, 1x2, Shallow',
    'ff_ramp_2x2': 'Ramp, 2x2', 'ff_ramp_3': 'Ramp, Bridge, Small', 'ff_ramp_4': 'Ramp, Bridge, Medium',
    'ff_ramp_4x2': 'Ramp, XL', 'ff_ramp_5': 'Ramp, Bridge, Large', 'ff_ramp_circle_large': 'Ramp, Circular, Large',
    'ff_ramp_circle_small': 'Ramp, Circular, Small', 'ff_ramp_plat': 'Platform, Ramped', 'ff_stair_case': 'Staircase',
    'ff_tunnel_3x3': 'Tunnel, Long', 'ff_walkway_small': 'Walkway, Large', 'ff_wall_2x2_window': 'Window, Double',
    'ff_wall_2x4': 'Wall, Double',
}

# Void pieces with no spec table, derived from Void's own collision geometry by the spec 06 rules (user decision
# 2026-11-26, spec 06: "Derive magnets as best you can when you have no template"). Positions are the measured
# construction planes (collision surfaces of objects\levels\forge\<name> in Void_20261128_v3); frames: forward =
# outward face normal (U5), up +Z. Not authored: rocks and the grid (U10), Sniper Nest and Glass Sail (user
# decision, U10).
PX, NX, PY, NY = [1., 0., 0.], [-1., 0., 0.], [0., 1., 0.], [0., -1., 0.]
UP = [0., 0., 1.]


def box(x, y, z0, z1):
    """3.1 Box: midpoints of the 8 horizontal edges (top and bottom of each side face)."""
    rows = []
    for f, p in ((PX, (x, 0)), (NX, (-x, 0)), (PY, (0, y)), (NY, (0, -y))):
        rows += [([p[0], p[1], z1], f), ([p[0], p[1], z0], f)]
    return rows


def wall(x, y, z0, z1):
    """3.2 Wall: on each large face, top-edge and bottom-edge midpoints and both side edges at mid-height."""
    zm = (z0 + z1) / 2
    rows = []
    for f, yy in ((PY, y), (NY, -y)):
        rows += [([0, yy, z1], f), ([0, yy, z0], f), ([x, yy, zm], f), ([-x, yy, zm], f)]
    return rows


AUTHORED = [
    # name, kind, Void object name, rows, measured basis
    ('Block 1x1', 'Box', 'ff_plat_1x1', box(0.5, 0.5, -0.5, 0.5),
     'sides X,Y=+-0.5 from Z -0.5 to 0.5 (the 0.52 top is a 0.02 raised panel: trim, U1)'),
    ('Block 3x3, Tall', 'Box', 'ff_plat_3x3_tall', box(1.5, 1.5, -1.5, 1.5), 'cube X,Y,Z=+-1.5'),
    ('Block 4x4, Short', 'Box', 'ff_plat_4x4_short', box(2.0, 2.0, -0.25, 0.25), 'X,Y=+-2, Z=+-0.25'),
    ('Block 5x5, Flat', 'Box', 'ff_plat_5x5_flat', box(2.5, 2.5, -0.1, 0.1), 'X,Y=+-2.5, Z=+-0.1'),
    ('Window', 'Wall', 'ff_wall_2x1_window', wall(1.0, 0.1, -0.5, 0.495),
     'large faces Y=+-0.1, ends X=+-1, Z -0.5..0.495; the top is the narrow cap top (0.075 off the large face, '
     'where the construction planes meet) so stacked walls seat on the cap; the window adds none (3.2)'),
    ('Door, Double', 'Wall', 'ff_wall_2x1_door', [
        ([0, 0.1, 0.994], PY), ([0.925, 0.1, 0.0], PY), ([0, -0.1, 0.994], NY), ([-0.925, 0.1, 0.0], PY),
        ([-0.925, -0.1, 0.0], NY), ([0.925, -0.1, 0.0], NY), ([0.925, 0.1, 0.497], PY), ([0.925, -0.1, 0.497], NY),
        ([-0.925, 0.1, 0.497], PY), ([-0.925, -0.1, 0.497], NY)],
     'door wall (3.2) with the roles of Door, 2: faces Y=+-0.1, arched doorway between posts X=+-0.85..1.0 (post '
     'centres +-0.925); top centre of each face at the cap top 0.994, each post foot at Z=0 and at mid-height 0.497'),
    ('Wall, Corner', 'Wall', 'ff_wall_2x1_corner', [
        ([1.4, -0.7, 0.495], PX), ([1.4, -0.7, -0.495], PX), ([1.4, -0.5, 0.495], PX), ([1.4, -0.5, -0.495], PX),
        ([-0.6, 1.3, 0.495], PY), ([-0.6, 1.3, -0.495], PY), ([-0.4, 1.3, 0.495], PY), ([-0.4, 1.3, -0.495], PY)],
     'L of two 0.2-thick arms: X arm faces Y=-0.7/-0.5 ending at X=1.4, Y arm faces X=-0.6/-0.4 ending at Y=1.3, '
     'Z +-0.495; curved-wall rule (3.2): both faces at top and bottom of each free end, forward along the end'),
    ('Ramp, 2x2, Steep', 'Ramp / wedge', 'ff_ramp_2x2_steep', [([-1.0, 0, 0.0], NX), ([1.0, 0, 2.0], PX)],
     'hollow wedge like Ramp, 2x2 rising from X=-1, Z=0 to X=1, Z=2: low-end bottom and high-end top midpoints (3.4)'),
    ('Bridge, Diagonal, Small', 'Bridge / walkway', 'ff_bridge_diag_short', [([2.0, -1.0, 0.0], PX), ([-1.0, 2.0, 0.0], PY)],
     'Bridge Diag at 4x4: end faces X=2 (Y -2..0) and Y=2 (X -2..0), deck Z=0 (3.5; one per end, as Bridge Diag)'),
    ('Tunnel, Short', 'Bridge / walkway', 'ff_tunnel_2x1', [
        ([0, -0.5, 2.0], NY), ([0.8, -0.5, 0.0], NY), ([-0.8, 0.5, 0.0], PY), ([0, 0.5, 2.0], PY),
        ([-1.0, 0, 1.9], NX), ([1.0, 0, 1.9], PX), ([-0.8, -0.5, 0.0], NY), ([-1.0, 0, 0.0], NX), ([1.0, 0, 0.0], PX),
        ([0.8, 0.5, 0.0], PY)],
     'the 10 roles of Tunnel, Long on our piece: mouths Y=+-0.5, walls between X=+-0.6 and +-1.0 (mouth sides at the '
     'wall centre +-0.8, floor Z=0), mouth top centre Z=2.0, outer sides X=+-1 at floor and at 1.9 below the roof chamfer'),
    ('Platform, Large', 'Structure', 'ff_plat_tower_4x4', box(2.0, 2.0, 0.0, 1.0) + [
        ([1.2, 0, -2.0], PX), ([-1.2, 0, -2.0], NX), ([0, 1.2, -2.0], PY), ([0, -1.2, -2.0], NY)],
     '4x4 deck X,Y=+-2 from Z 0 to 1 (box rule, 3.1) on a pedestal X,Y=+-1.2, solid to Z=-1.5 then four corner '
     'legs to Z=-2: one virtual foot at the middle of each pedestal side at Z=-2 (0.5 from the nearest leg, as '
     'Bunker Stair #9) so the platform centres on what it stands on (3.9, U2)'),
]
AUTHORED_OBJECTS = {obj: name for name, _, obj, _, _ in AUTHORED}
AX = {'X': 0, 'Y': 1, 'Z': 2}
NUM = r'(-?\d+(?:\.\d+)?)'

# Hand-authored rows keyed by (piece name, magnet number): (x, y, z), each with
# the reason. Empty unless the parser cannot read a row.
OVERRIDES = {}


def axis_vector(sign_axis):
    v = [0.0, 0.0, 0.0]
    v[AX[sign_axis[1]]] = 1.0 if sign_axis[0] == '+' else -1.0
    return v


def frame(text):
    m = re.match(r'faces ([+-][XYZ]), up ([+-][XYZ])$', text)
    if m:
        return axis_vector(m.group(1)), axis_vector(m.group(2))
    m = re.match(r'faces horizontal at ' + NUM + r' deg from \+X toward \+Y, up \+Z$', text)
    if m:
        a = math.radians(float(m.group(1)))
        return [math.cos(a), math.sin(a), 0.0], [0.0, 0.0, 1.0]
    m = re.match(r'faces \(' + NUM + ', ' + NUM + ', ' + NUM + r'\), up \(' + NUM + ', ' + NUM + ', ' +
                 NUM + r'\)$', text)
    if m:
        return [float(m.group(i)) for i in (1, 2, 3)], [float(m.group(i)) for i in (4, 5, 6)]
    raise ValueError('frame: ' + text)


def features(text):
    out = {}
    for m in re.finditer(r'\b([XYZ])=' + NUM + r' (?:plane|bbox extreme)', text):
        out.setdefault(m.group(1), float(m.group(2)))
    return out


def place(loc, feat, bounds):
    lo = {a: bounds[a][0] for a in 'XYZ'}
    hi = {a: bounds[a][1] for a in 'XYZ'}
    centre = {a: (lo[a] + hi[a]) / 2 for a in 'XYZ'}
    loc = re.sub(r'\*\*.*?\*\*', '', loc)
    loc = re.sub(r'\(on the construction planes[^)]*\)', '', loc).strip()
    p = {}

    def extreme(sign, a):
        if a in feat:
            return feat[a]
        return hi[a] if sign == '+' else lo[a]

    face = None
    m = re.search(r'the ([+-])([XY])-facing plane at \2=' + NUM, loc)
    if m:
        face = m.group(2)
        p[face] = float(m.group(3))
    if face is None:
        m = re.search(r'(?:^|of |; )([XY])=' + NUM + r', facing ([+-])\1, off any measured', loc)
        if m:
            face = m.group(1)
            p[face] = float(m.group(2))
    if face is None:
        m = re.search(r'the ([+-])([XY]) face', loc)
        if m:
            face = m.group(2)
            p[face] = extreme(m.group(1), face)
    if face is None:
        m = re.search(r'the ([XY]) centre plane', loc)
        if m:
            face = m.group(1)
            p[face] = centre[face]
    for m in re.finditer(r'\b([XY])=' + NUM + r' \(-?\d+% across', loc):
        p.setdefault(m.group(1), float(m.group(2)))
    for m in re.finditer(r'on the measured ([XY])=' + NUM + ' plane', loc):
        p.setdefault(m.group(1), float(m.group(2)))
    for m in re.finditer(r'at the ([+-])([XY]) extreme', loc):
        p.setdefault(m.group(2), extreme(m.group(1), m.group(2)))
    m = re.search(r'(top|bottom) corner at the ([+-])([XY]) end', loc)
    if m:
        p.setdefault(m.group(3), extreme(m.group(2), m.group(3)))
    if 'centred in X' in loc:
        p.setdefault('X', centre['X'])
    if 'centred in Y' in loc:
        p.setdefault('Y', centre['Y'])
    for a in 'XY':
        if a not in p and ('centred across it' in loc or loc.startswith('middle of')):
            p[a] = centre[a]
    zfeat = feat.get('Z')
    if re.search(r'top face', loc):
        p['Z'] = zfeat if zfeat is not None else hi['Z']
    elif re.search(r'bottom face', loc):
        p['Z'] = zfeat if zfeat is not None else lo['Z']
    else:
        m = re.search(r'at (?:the level of the horizontal surface )?' + NUM + ' above the base', loc)
        if m:
            p['Z'] = lo['Z'] + float(m.group(1))
        elif re.search(r'\btop edge\b|at top\b|top corner', loc):
            p['Z'] = zfeat if zfeat is not None else hi['Z']
        elif re.search(r'\bbottom edge\b|at bottom\b|bottom corner', loc):
            p['Z'] = zfeat if zfeat is not None else lo['Z']
        elif 'mid-height' in loc:
            p['Z'] = zfeat if zfeat is not None else centre['Z']
    missing = [a for a in 'XYZ' if a not in p]
    if missing:
        raise ValueError('cannot place %s: %s' % (missing, loc))
    return [p['X'], p['Y'], p['Z']]


def fl(v):
    if abs(v) < 1e-9:
        v = 0.0
    s = ('%.4f' % v).rstrip('0').rstrip('.')
    if s in ('-0', ''):
        s = '0'
    return s + ('.f' if '.' not in s else 'f')


def vec(v):
    return '{' + ', '.join(fl(x) for x in v) + '}'


def tokens(name):
    words = re.findall(r'[a-z0-9]+', name.lower())
    return frozenset(w for w in words if w not in ('ff', 'forge'))


def main():
    palettes = json.load(open(PALETTES)) if PALETTES else {}
    text = open(SPEC, encoding='utf8').read()
    body = text.split('## 7. Exact per-piece magnet sets', 1)[1]
    body = body.split('## User decision, 2026-11-26', 1)[0]
    pieces = re.split(r'\n#### ', body)[1:]
    out_pieces, problems, total, unbound = [], [], 0, []
    for chunk in pieces:
        head = chunk.split('\n', 1)[0]
        m = re.match(r'(.*) \((.*), (\d+) magnets?\)$', head)
        name, kind, count = m.group(1), m.group(2), int(m.group(3))
        em = re.search(r'^Entries: (.*?)\. Our bounds X ' + NUM + r'\.\.' + NUM + ', Y ' + NUM + r'\.\.' + NUM +
                       ', Z ' + NUM + r'\.\.' + NUM, chunk, re.M)
        entries = [(MAPS[k], int(v, 16)) for k, v in re.findall(r'(Gulch|Cove) (0x[0-9A-F]+)', em.group(1))]
        bounds = {'X': (float(em.group(2)), float(em.group(3))), 'Y': (float(em.group(4)), float(em.group(5))),
                  'Z': (float(em.group(6)), float(em.group(7)))}
        rows = []
        for line in chunk.splitlines():
            if not re.match(r'^\| \d+ \|', line):
                continue
            cols = [c.strip() for c in line.strip().strip('|').split('|')]
            n = int(cols[0])
            f, u = frame(cols[2])
            try:
                pos = OVERRIDES.get((name, n)) or place(cols[1], features(cols[3]), bounds)
            except ValueError as e:
                problems.append('%s #%d: %s' % (name, n, e))
                pos = None
            rows.append((n, pos, f, u))
        if len(rows) != count:
            problems.append('%s: %d rows, header says %d' % (name, len(rows), count))
        total += len(rows)
        out_pieces.append((name, kind, entries, rows))
    for name, kind, obj, rows, basis in AUTHORED:
        out_pieces.append((name, kind + '; derived from Void geometry: ' + basis, [],
                           [(k + 1, pos, f, UP) for k, (pos, f) in enumerate(rows)]))
        total += len(rows)
    if problems:
        print('\n'.join(problems))
        sys.exit(1)
    lines = ['// Generated by halo3mp/tools/forge/generate_magnet_tables.py from',
             '// tools/h4-forge/spec/06-magnet-placement-rules.md section 7. Do not edit by hand:',
             '// change the generator (or its OVERRIDES) and regenerate.',
             "// Positions are in each piece's own frame (Z up); order is the spec order.",
             '// Bound by piece name to the Forge palettes of the installed maps (tools/forge/palettes.json).',
             '#include "forge_core.h"', '', 'namespace forge {', 'namespace {']
    tables = []
    for i, (name, kind, entries, rows) in enumerate(out_pieces):
        lines.append('// %s (%s, %d magnets)' % (name, kind, len(rows)))
        lines.append('constexpr MagnetDef kPiece%d[] = {' % i)
        for n, pos, f, u in rows:
            lines.append('    {%s, %s, %s},  // %d' % (vec(pos), vec(f), vec(u), n))
        lines.append('};')
        bound = []
        base_names = set()
        for mp in MAPS.values():
            base_names |= set(palettes.get(str(mp), {}).get('pieces', {}))
        for mp, pal in sorted(palettes.items()):
            for pname, tag in pal['pieces'].items():
                if int(mp) == VOID:
                    ok = (pname in base_names and tokens(pname) == tokens(name)) or VOID_NAMES.get(pname) == name \
                        or AUTHORED_OBJECTS.get(pname) == name
                else:
                    ok = tokens(pname) == tokens(name)
                if ok:
                    bound.append((int(mp), tag, pname))
        if not palettes:
            bound = [(mp, tag, '') for mp, tag in entries]
        for mp, tag, pname in bound:
            tables.append('    {%d, 0x%08X, "%s", kPiece%d, %d},  // %s' % (mp, tag, name.replace('"', ''), i, len(rows), pname))
        if palettes and not bound:
            unbound.append(name)
    lines += ['}  // namespace', '', 'constexpr MagnetTable kTables[] = {'] + tables + ['};', '',
              'const MagnetTable* FindMagnets(uint32_t map, uint32_t tag) {',
              '  if (!AdvancedForgeMap(map)) return nullptr;',
              '  for (const auto& t : kTables)',
              '    if (t.map == map && t.tag == tag) return &t;',
              '  return nullptr;', '}', '',
              '// User decisions: Forge Gulch (1730) and Force Cove (1731), 2026-11-26; Void (1755), 2026-11-28.',
              'bool AdvancedForgeMap(uint32_t map) { return map == 1730 || map == 1731 || map == 1755; }', '',
              '}  // namespace forge', '']
    open(OUT, 'w', encoding='utf8', newline='\n').write('\n'.join(lines))
    print('pieces %d, bound entries %d, magnets %d' % (len(out_pieces), len(tables), total))
    if unbound:
        print('not in the installed maps (%d): %s' % (len(unbound), ', '.join(unbound)))


main()
