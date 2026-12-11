"""Record every guest draw (pixel/vertex shader fingerprint, index count, GPU time) over three frames at one camera
spot, with the installed Spartan.exe on a hidden desktop. Uses the port's opt-in DrawGpuProbe (draw_gpu_probe.h):
OPENH3M_DRAW_GPU_DIR names the output folder and an 'arm' file in it starts the three-frame capture. One run per spot.

Usage: capture_draws.py <label> <map> <points file> [--package <LIVE container>]
Output: C:/X360/ISOs/H3M/.local/OpenH3M-source/.local/map-benchmarks/drawcount/<label>-<n>/draw-gpu.csv (+ run folders
under C:/Programming/GitHub/OpenH3M/.local/drawcount/runs)."""
import argparse, os, subprocess, sys, threading, time, shutil
from pathlib import Path
ROOT = Path('C:/Programming/GitHub/OpenH3M')
BENCH = Path('C:/X360/ISOs/H3M/.local/OpenH3M-source/.local/map-benchmarks/drawcount')
PY = r'C:\Users\smmel\AppData\Local\Programs\Python\Python312\python.exe'
GAME = Path('C:/X360/OpenH3M')
p = argparse.ArgumentParser(); p.add_argument('label'); p.add_argument('map'); p.add_argument('points', type=Path)
p.add_argument('--package', type=Path, default=GAME / 'content/0000000000000000/4D5307E6/00000002/SkyBridge_20261119_v1')
p.add_argument('--settle', type=float, default=6.0, help='seconds after the camera is placed before recording')
a = p.parse_args()
points = [l for l in a.points.read_text().splitlines() if l.strip()]
for n, line in enumerate(points, 1):
    out = BENCH / f'{a.label}-{n}'; run = ROOT / '.local/drawcount/runs' / f'{a.label}-{n}'
    for d in (out, run):
        if d.exists(): shutil.rmtree(d)
    out.mkdir(parents=True); one = ROOT / '.local/drawcount/runs' / f'{a.label}-{n}.txt'; one.parent.mkdir(parents=True, exist_ok=True)
    one.write_text(line + '\n')
    while 'spartan.exe' in subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower(): time.sleep(5)
    env = dict(os.environ); env['OPENH3M_DRAW_GPU_DIR'] = str(out)
    cmd = [PY, '-B', str(ROOT / 'tools/map-review/speed-review/run_pc_port.py'), '--build', str(GAME), '--exe', str(GAME / 'Spartan.exe'),
           '--game', str(GAME / 'game'), '--package', str(a.package), '--map', a.map, '--run', str(run), '--seconds', '170',
           '--benchmark-points', str(one), '--captures', '150000',
           '--extra-args=--halo3mp_benchmark_uncapped=true --d3d12_log_frame_workload=true']
    armed = {}
    def watch():
        log = run / 'runtime.log'; t0 = time.time()
        while time.time() - t0 < 170:
            try:
                if b'map-benchmark] placed' in log.read_bytes():
                    time.sleep(a.settle); (out / 'arm').write_text('1'); armed['at'] = time.time() - t0; return
            except OSError: pass
            time.sleep(1)
    th = threading.Thread(target=watch, daemon=True); th.start()
    r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    th.join(1)
    csv = out / 'draw-gpu.csv'
    complete = csv.exists() and '# capture_complete=1' in csv.read_text()
    print(f'{a.label}-{n}: armed at {armed.get("at", "never")}, capture {"complete" if complete else "INCOMPLETE"}', flush=True)
    for sub in ('bin', 'cache', '0000000000000000'): shutil.rmtree(run / sub, ignore_errors=True)
