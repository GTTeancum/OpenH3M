"""Load one custom-map package in the PC port without touching the user's desktop.

The game runs on a separate, never-displayed Windows desktop, muted, and is driven only by
its own timed input script; screenshots are the game's own guest-output captures. Nothing is
sent to the interactive desktop: no focus change, no cursor movement, no OS input.
"""
import argparse, ctypes as C, hashlib, json, os, shutil, subprocess, sys, time
from ctypes import wintypes as W
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools/warlock-conversion/snapshot/tools'))
from dlc_menu_route import menu_route

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--build', type=Path, required=True, help='folder with halo3mp.exe and its DLLs')
p.add_argument('--game', type=Path, required=True, help='extracted disc folder (default.xex, maps, ...)')
p.add_argument('--package', type=Path, required=True, help='LIVE container to install')
p.add_argument('--map', required=True, help='internal map name, e.g. reactor')
p.add_argument('--run', type=Path, required=True, help='new run folder inside the repository')
p.add_argument('--seconds', type=int, default=170)
p.add_argument('--captures', default=None)
p.add_argument('--extra-args', default='', help='extra game options, space separated')
p.add_argument('--extra-input', default='', help='extra steps, e.g. 120000:RSSLOWRIGHT+20000')
p.add_argument('--layout-downs', type=int, default=0, help='pick the saved layout this many rows below the built-in entry')
p.add_argument('--headless', action='store_true')
p.add_argument('--benchmark-points', type=Path, help='text file of up to 3 lines: x y z yaw; uses the built-in spawn benchmark')
p.add_argument('--benchmark-seconds', type=int, default=20)
p.add_argument('--fpsunlock', action='store_true')
p.add_argument('--timing', action='store_true', help='log per-frame present/GPU timing')
p.add_argument('--skip-install', action='store_true')
p.add_argument('--no-mute', action='store_true')
p.add_argument('--forge', action='store_true', help='start the map in Forge instead of Custom Games (one entry lower on the main menu)')
p.add_argument('--installed', type=Path, help='run an installed portable copy in place (DIR/Spartan.exe) with no folder options: it must find DIR/game and DIR/content itself')
p.add_argument('--exe', type=Path, help='run this game executable in place (e.g. the installed C:/X360/OpenH3M/Spartan.exe, so its own '
               'settings file applies and no copy needs a firewall rule) with the run folder own user-data and cache folders; '
               'the package is installed only into the run folder, never into the installed game')
p.add_argument('--user-data-root', type=Path, help='use this user-data folder (e.g. an installed content folder) instead of the run folder')
a = p.parse_args()
run = a.run.resolve(); assert run.is_relative_to(ROOT) and not run.exists()
build = a.build.resolve(strict=True); game = a.game.resolve(strict=True); package = a.package.resolve(strict=True)
(run / 'bin').mkdir(parents=True)
if a.installed:
    installed = a.installed.resolve(strict=True); exe = installed / 'Spartan.exe'; assert exe.is_file()
    a.user_data_root = installed / 'content'   # only for the menu route; not passed to the game
elif a.exe:
    exe = a.exe.resolve(strict=True)
else:
    for f in build.iterdir():
        if f.suffix.lower() in ('.exe', '.dll') and (f.name.startswith(('halo3mp', 'rex')) or f.name.lower().startswith('sdl')):
            shutil.copy2(f, run / 'bin' / f.name)
    exe = run / 'bin' / 'halo3mp.exe'; assert exe.is_file()
route_dirs = (a.user_data_root,) if a.user_data_root else ()
# installed LIVE containers hold their .mapinfo inside the container: copy each one out for the menu route (the installed
# copy, or --user-data-root naming an installed content folder with another --exe, 2026-12-12)
live_dir = (a.user_data_root.resolve() / '0000000000000000' / '4D5307E6' / '00000002') if a.user_data_root else None
if a.installed or (live_dir and live_dir.is_dir()):
    from verify_dlc_stfs import read_directory, data_block
    infos = run / 'installed-mapinfo'; infos.mkdir()
    content = live_dir
    for f in (content.iterdir() if content.is_dir() else ()):
        if not f.is_file(): continue
        with f.open('rb') as st:
            try: cbase, cdir, _ = read_directory(st)
            except Exception: continue
            for off in range(0, len(cdir), 64):
                row = cdir[off:off + 64]
                if not row[:40].split(bytes(1))[0].endswith(b'.mapinfo'): continue
                first = int.from_bytes(row[47:50], 'little'); size = int.from_bytes(row[52:56], 'big'); data = bytearray()
                for k in range((size + 4095) // 4096):
                    st.seek(cbase + data_block(first + k) * 4096); data += st.read(4096)
                (infos / (f.name + '.mapinfo')).write_bytes(bytes(data[:size]))
    route_dirs = (infos,)
direction, steps = menu_route(game / 'maps/info', route_dirs, package, a.map)
inp = ['45000:DOWN+220', '46000:A+250', '55000:UP+220', '56000:A+250']
if a.forge: inp.insert(1, '45500:DOWN+220')   # same route as run_stock_map.py --forge
inp += [f'{58000 + n * 700}:{direction}+250' for n in range(steps)]
confirm = max(70000, 58000 + steps * 700 + 500); delay = confirm - 70000
# a saved layout: N rows below the map's own entry; the list needs up to 1.5 s to open (presses 0.5 s after it were lost, 2026-12-22)
wait = 1000 + a.layout_downs * 400 if a.layout_downs else 0
inp += [f'{confirm}:A+250'] + [f'{confirm + 1800 + k * 400}:DOWN+180' for k in range(a.layout_downs)]
inp += [f'{72000 + delay + wait}:A+250', f'{74000 + delay + wait}:DOWN+220', f'{95000 + delay}:A+250']
if a.fpsunlock:
    # With the frame cap off, long menu presses repeat; keep them short.
    inp = [step.rsplit('+', 1)[0] + '+50' for step in inp]
if a.extra_input: inp += a.extra_input.split(',')
roots = [] if a.installed else [f'--game_data_root={game}', f'--user_data_root={a.user_data_root.resolve() if a.user_data_root else run}', f'--cache_root={run / "cache"}']
args = [str(exe)] + roots + [
        f'--log_file={run / "runtime.log"}', '--keyboard_controller=false',
        '--input_script=' + ','.join(inp), '--input_script_button_state=true', '--input_script_keystrokes=false',
        '--log_level=debug', '--log_max_file_size_mb=5', '--log_max_files=4',
        f'--halo3mp_capture_guest_output_path={run / "shot.png"}']
if a.benchmark_points:
    # The port only accepts points files under the earlier workspace's map-benchmarks folder.
    bench_root = Path('C:/X360/ISOs/H3M/.local/OpenH3M-source/.local/map-benchmarks/speed-review')
    bench_root.mkdir(parents=True, exist_ok=True); dest = bench_root / (run.name + '.txt')
    dest.write_text(a.benchmark_points.read_text())
    args += [f'--halo3mp_benchmark_map={a.map}', f'--halo3mp_benchmark_points={dest.as_posix()}', f'--halo3mp_benchmark_seconds={a.benchmark_seconds}']
if a.captures or not a.benchmark_points:
    args.append('--halo3mp_capture_guest_output_times_ms=' + (a.captures or '60000,71500,110000,130000,150000'))
if a.fpsunlock: args.append('--fpsunlock')
args += a.extra_args.split()
if a.timing: args += ['--d3d12_log_present_timing=true', '--d3d12_slow_preparation_ms=8']
if a.headless: args.append('--headless=true')
if not a.skip_install: args.append(f'--halo3mp_install_content={package}')
if not a.no_mute: args.append('--audio_mute=true')
(run / 'launch.json').write_text(json.dumps(dict(args=args, route=dict(direction=direction, steps=steps),
    exe_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(), package_sha256=hashlib.sha256(package.read_bytes()).hexdigest()), indent=1))

# --- start on a separate desktop so no window can appear or take focus on the user's desktop ---
user32 = C.WinDLL('user32', use_last_error=True); kernel32 = C.WinDLL('kernel32', use_last_error=True)
class STARTUPINFOW(C.Structure):
    _fields_ = [('cb', W.DWORD), ('lpReserved', W.LPWSTR), ('lpDesktop', W.LPWSTR), ('lpTitle', W.LPWSTR), ('dwX', W.DWORD), ('dwY', W.DWORD),
                ('dwXSize', W.DWORD), ('dwYSize', W.DWORD), ('dwXCountChars', W.DWORD), ('dwYCountChars', W.DWORD), ('dwFillAttribute', W.DWORD),
                ('dwFlags', W.DWORD), ('wShowWindow', W.WORD), ('cbReserved2', W.WORD), ('lpReserved2', C.c_void_p),
                ('hStdInput', W.HANDLE), ('hStdOutput', W.HANDLE), ('hStdError', W.HANDLE)]
class PROCESS_INFORMATION(C.Structure):
    _fields_ = [('hProcess', W.HANDLE), ('hThread', W.HANDLE), ('dwProcessId', W.DWORD), ('dwThreadId', W.DWORD)]
user32.CreateDesktopW.restype = W.HANDLE
user32.CreateDesktopW.argtypes = [W.LPCWSTR, W.LPCWSTR, C.c_void_p, W.DWORD, W.DWORD, C.c_void_p]
kernel32.CreateProcessW.argtypes = [W.LPCWSTR, W.LPWSTR, C.c_void_p, C.c_void_p, W.BOOL, W.DWORD, C.c_void_p, W.LPCWSTR, C.POINTER(STARTUPINFOW), C.POINTER(PROCESS_INFORMATION)]
desk_name = 'OpenH3MHiddenTest'
desk = user32.CreateDesktopW(desk_name, None, None, 0, 0x10000000, None)  # GENERIC_ALL
if not desk: raise C.WinError(C.get_last_error())
si = STARTUPINFOW(); si.cb = C.sizeof(si); si.lpDesktop = desk_name; pi = PROCESS_INFORMATION()
cmd = C.create_unicode_buffer(subprocess.list2cmdline(args))
if not kernel32.CreateProcessW(None, cmd, None, None, False, 0x08000000, None, str(run), C.byref(si), C.byref(pi)):  # CREATE_NO_WINDOW
    raise C.WinError(C.get_last_error())
print('started pid', pi.dwProcessId, 'on desktop', desk_name, 'route', direction, steps, flush=True)
kernel32.WaitForSingleObject.argtypes = [W.HANDLE, W.DWORD]
state = kernel32.WaitForSingleObject(pi.hProcess, a.seconds * 1000)
code = W.DWORD(0)
if state != 0:
    kernel32.TerminateProcess(pi.hProcess, 0); kernel32.WaitForSingleObject(pi.hProcess, 5000); outcome = 'ended by time limit'
else:
    kernel32.GetExitCodeProcess(pi.hProcess, C.byref(code)); outcome = f'exited by itself, code {code.value:#x}'
kernel32.CloseHandle(pi.hThread); kernel32.CloseHandle(pi.hProcess); user32.CloseDesktop(desk)
shots = sorted(x.name for x in run.glob('*.png'))
import re
bench = []
for log in sorted(run.glob('runtime*.log')):
    for text in log.read_text(errors='replace').splitlines():
        m = re.search(r'\[map-benchmark\] ((?:RESULT|FAILED|COMPLETE).*)', text)
        if m: bench.append(m.group(1))
for line in bench: print('  ', line)
print(outcome, '| captures:', shots)
(run / 'result.json').write_text(json.dumps(dict(outcome=outcome, captures=shots, benchmark=bench), indent=1))
