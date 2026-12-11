"""Run a Blender 4.5 script for the Sky Bridge hand-edit file on a private desktop with a repo-local profile.
Usage: python launch.py <script.py> [timeout_seconds]"""
import os, sys
from pathlib import Path
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\asset-library')
from hidden_run import run
BLENDER = r'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe'
OUT = Path(r'C:\Programming\GitHub\OpenH3M\.local\skybridge')
script = Path(sys.argv[1]).resolve(); timeout = int(sys.argv[2]) if len(sys.argv) > 2 else 3600
env = dict(os.environ)
for k, sub in (('TEMP', 'temp'), ('TMP', 'temp'), ('BLENDER_USER_CONFIG', 'profile/blender')):
    (OUT / sub).mkdir(parents=True, exist_ok=True); env[k] = str(OUT / sub)
env['PYTHONDONTWRITEBYTECODE'] = '1'; env['PYTHONUNBUFFERED'] = '1'
code, text = run([BLENDER, '--background', '--factory-startup', '--python-exit-code', '1', '--python', str(script)],
                 str(OUT), OUT / (script.stem + '.log'), timeout=timeout, env=env)
print('exit', code); print(text[-4000:])
