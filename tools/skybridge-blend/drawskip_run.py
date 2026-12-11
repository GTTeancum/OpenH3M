"""One run that measures what each kind of drawing costs: at every benchmark spot the port leaves out one group of draws
at a time (the opt-in DrawSkip switch in the port's graphics library, draw_skip.h) and the frame rate is read for each.

Groups are built from earlier DrawGpuProbe captures of the same map (capture_draws.py), labelled by group_draws.py.
The installed Spartan.exe is run in place (no firewall prompt) with the diagnostic graphics library swapped in for the
run only; the installed library is put back afterwards, whatever happens.

Usage: drawskip_run.py <label> <map file> <package> <points file> <capture csv> [more csv ...]
Output: C:/Programming/GitHub/OpenH3M/.local/drawskip/<label>/result.txt (+ result.json, screenshots)."""
import collections, csv, json, os, re, shutil, subprocess, sys, threading, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import group_draws as G

ROOT = Path('C:/Programming/GitHub/OpenH3M')
BENCH = Path('C:/X360/ISOs/H3M/.local/OpenH3M-source/.local/map-benchmarks/drawskip')
PY = r'C:\Users\smmel\AppData\Local\Programs\Python\Python312\python.exe'
GAME = Path('C:/X360/OpenH3M')
DLL_INSTALLED = GAME / 'rexgpu-xenos.dll'
DLL_KEEP = ROOT / '.local/drawskip/rexgpu-xenos.installed.dll'
DLL_SKIP = ROOT / '.local/drawskip/rexgpu-xenos.drawskip.dll'
SETTLE, STEP = 4.0, 4.0          # seconds after placement before the first state; seconds per state

label, mapfile, package, points = sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
csvs = sys.argv[5:]

# ---- groups: pixel-shader hashes seen in the captures, by what they draw ----
table, vtable = G.programs(mapfile)
hashes = collections.defaultdict(set)
for f in csvs:
    for r in csv.DictReader(l for l in open(f) if not l.startswith('#')):
        h = int(r['shader'])
        if h == 0: continue
        info = table.get(h)
        fam, pas, see = G.label(info)
        g = info[0] if info else None
        if g == 'glps' or fam == 'engine pass': key = 'engine'
        elif fam.startswith(('particle', 'contrail', 'beam', 'light_volume')): key = 'particles'
        elif fam.startswith('decal'): key = 'decals'
        elif see: key = 'seethrough'
        elif pas == 'dynamic light': key = 'dynlight'
        elif pas == 'texture pass': key = 'solid_texture'
        elif pas == 'lighting pass': key = 'solid_lighting'
        else: key = 'other'
        hashes[key].add(h)
GROUPS = {   # name -> entries; order is the order of the run
    'none': [],
    'lights_shadows': sorted(hashes['dynlight']) + ['PS0_BIG'],
    'seethrough': sorted(hashes['seethrough']),
    'particles': sorted(hashes['particles']),
    'decals': sorted(hashes['decals']),
    'solid_lighting': sorted(hashes['solid_lighting']),
    'solid_texture': sorted(hashes['solid_texture']),
    'solid_half': sorted(hashes['solid_texture'] | hashes['solid_lighting']) + ['HALF'],
    'solid_all': sorted(hashes['solid_texture'] | hashes['solid_lighting']),
    'engine': sorted(hashes['engine']),
    'housekeeping': ['PS0_SMALL'],
    'everything': ['ALL'],
    'none_again': [],
}
SCHEDULE = list(GROUPS)
assert SETTLE + STEP * len(SCHEDULE) <= 59

out = BENCH / label; run = ROOT / '.local/drawskip' / label
for d in (out, run):
    if d.exists(): shutil.rmtree(d)
out.mkdir(parents=True)
for name, entries in GROUPS.items():
    if name.startswith('none'): continue
    (out / f'{name}.txt').write_text(''.join(f'{e}\n' for e in entries))
(out / 'state').write_text('none\n')

# ---- run ----
while 'spartan.exe' in subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower(): time.sleep(10)
assert DLL_KEEP.read_bytes() == DLL_INSTALLED.read_bytes(), 'installed graphics library changed since it was kept'
env = dict(os.environ); env['OPENH3M_DRAW_SKIP_DIR'] = str(out)
n_points = len([l for l in points.read_text().splitlines() if l.strip()])
cmd = [PY, '-B', str(ROOT / 'tools/map-review/speed-review/run_pc_port.py'), '--build', str(GAME), '--exe', str(GAME / 'Spartan.exe'),
       '--game', str(GAME / 'game'), '--package', str(package), '--map', 'sky_bridge', '--run', str(run / 'pain'),
       '--seconds', str(130 + 62 * n_points), '--benchmark-points', str(points), '--benchmark-seconds', '60',
       '--captures', ','.join(str(int((112 + 62 * k + 6) * 1000)) for k in range(n_points)),
       '--extra-args=--halo3mp_benchmark_uncapped=true --d3d12_log_frame_workload=true']
sched_log = []; others = {'max': 0}
def watch():
    t0 = time.time(); seen = 0
    while time.time() - t0 < 130 + 62 * n_points:
        others['max'] = max(others['max'], subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower().count('spartan.exe'))
        text = b''.join(f.read_bytes() for f in sorted((run / 'pain').glob('runtime*.log')) if f.is_file()) if (run / 'pain').exists() else b''
        placed = text.count(b'map-benchmark] placed')
        if placed > seen:
            seen = placed; time.sleep(SETTLE)
            for name in SCHEDULE:
                (out / 'state').write_text(name.replace('none_again', 'none') + '\n'); sched_log.append((seen, name, time.time()))
                time.sleep(STEP)
            (out / 'state').write_text('none\n')
        time.sleep(0.5)
th = threading.Thread(target=watch, daemon=True); th.start()
try:
    shutil.copy2(DLL_SKIP, DLL_INSTALLED)
    subprocess.run(cmd, env=env, capture_output=True, text=True)
finally:
    while 'spartan.exe' in subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower(): time.sleep(2)
    shutil.copy2(DLL_KEEP, DLL_INSTALLED)
    assert DLL_INSTALLED.read_bytes() == DLL_KEEP.read_bytes()
th.join(1)

# ---- read the log: frame rate per (spot, state) from the port's once-a-second workload lines ----
lines = []
for f in (run / 'pain').glob('runtime*.log'):
    for l in f.read_bytes().decode('latin1').splitlines():
        if '[workload]' in l or '[draw-skip]' in l or 'map-benchmark] placed' in l: lines.append(l)
lines.sort()
spot, state, fresh = 0, 'none', 0
acc = collections.defaultdict(list)
for l in lines:
    if 'map-benchmark] placed' in l: spot += 1; state = 'none'; fresh = 0; continue
    m = re.search(r'\[draw-skip\] active=(\S+)', l)
    if m: state = m.group(1); fresh = 0; continue
    m = re.search(r'fps=([0-9.]+) draws_per_frame=(\d+)', l)
    if m and spot:
        fresh += 1
        if fresh >= 2: acc[(spot, state)].append((float(m.group(1)), int(m.group(2))))
# states in schedule order; 'none' collects both the opening and closing baseline
res = {}
with open(run / 'result.txt', 'w') as o:
    if others['max'] > 1: o.write(f'WARNING: {others["max"]} game instances ran at once during this run; numbers are not valid\n')
    for s in range(1, spot + 1):
        o.write(f'spot {s}\n')
        for name in SCHEDULE:
            if name == 'none_again': continue
            v = acc.get((s, name), [])
            if not v: o.write(f'  {name:16s} no samples\n'); continue
            fps = sum(x for x, _ in v) / len(v); dr = sum(y for _, y in v) / len(v)
            res[f'{s}:{name}'] = dict(fps=round(fps, 1), draws=round(dr), samples=len(v))
            o.write(f'  {name:16s} {fps:6.1f} fps  {dr:6.0f} draws  ({len(v)} s)\n')
(run / 'result.json').write_text(json.dumps(dict(groups={k: len(v) for k, v in GROUPS.items()}, schedule=sched_log, results=res), indent=1))
for sub in ('bin', 'cache', '0000000000000000'): shutil.rmtree(run / 'pain' / sub, ignore_errors=True)
print((run / 'result.txt').read_text())
