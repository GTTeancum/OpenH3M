"""Walking tests on the PC port: place the player (benchmark point), push the left stick, log the body's height.
Usage: walk_test.py <package file | installed> <name> <x> <y> <z> <yaw radians> <input steps> [more tests: name x y z yaw input ...]
input steps use run_pc_port.py's --extra-input syntax, e.g. "125000:LSUP+3000" or "125000:LSUP+3000,125600:A+200".
Writes runs to C:\\Programming\\GitHub\\OpenH3M\\.local\\reflection-rebuild\\runs\\<name> and prints the body track."""
import re, subprocess, sys
from pathlib import Path
RUNS = Path(r'C:\Programming\GitHub\OpenH3M\.local\swordbase\runs'); RUNS.mkdir(parents=True, exist_ok=True)
GAME = Path(r'C:\X360\OpenH3M'); DLC = GAME / 'content/0000000000000000/4D5307E6/00000002'
PKG = sys.argv[1]; args = sys.argv[2:]; PKG_IS_FILE = PKG != 'installed'
if PKG == 'installed':
    # AGENTS.md: one LIVE copy per map, staged with the game; test the installed game in place
    PKG = str(next(DLC.glob('SwordBase_*')))
    WHERE = ['--installed', str(GAME), '--build', str(GAME), '--skip-install', '--package', PKG]   # --build unused here
else:
    WHERE = ['--candidate', str(GAME), '--build', str(GAME), '--package', PKG]   # --build unused here
for k in range(0, len(args), 6):
    name, x, y, z, yaw, steps = args[k:k + 6]
    run = RUNS / name
    if run.exists(): subprocess.run(['cmd', '/c', 'rmdir', '/s', '/q', str(run)])
    pts = RUNS / (name + '.txt'); pts.write_text(f'{x} {y} {z} {yaw}\n')
    box = f'{float(x)-0.5},{float(y)-0.5},{float(z)-2},{float(x)+0.5},{float(y)+0.5},{float(z)+1}'
    subprocess.run([sys.executable, r'C:\Programming\GitHub\OpenH3M\tools\swordbase-port\run_candidate.py' if PKG_IS_FILE else r'C:\Programming\GitHub\OpenH3M\tools\map-review\speed-review\run_pc_port.py',
        *WHERE, '--game', str(GAME / 'game'), '--map', 'sword_base',
        '--run', str(run), '--seconds', '145', '--benchmark-points', str(pts), '--benchmark-seconds', '5',
        '--extra-input', steps, '--captures', '124000,126000,129000',
        f'--extra-args=--halo3mp_benchmark_track_box={box}'], capture_output=True)
    text = ''.join(p.read_text(errors='replace') for p in sorted(run.glob('runtime*.log'), reverse=True))
    body = [m for m in re.findall(r'map-track\] t=(\d+) player unit=\S+ body=([-\d.]+),([-\d.]+),([-\d.]+)', text)]
    dead = sum(1 for m in re.findall(r'player unit=(\S+)', text) if m == '0xffffffff')
    print(f'== {name}: start ({x},{y},{z}) yaw {yaw}, input {steps}; frames without a living player: {dead}')
    last = None
    for t, bx, by, bz in body:
        cur = (round(float(bx), 2), round(float(by), 2), round(float(bz), 2))
        if cur != last: print('  ', int(t) // 1000, cur); last = cur
