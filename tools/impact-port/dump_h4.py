"""Dump Halo 4 kit tags with the kit's own ManagedBlam (TagEdit, hidden). Usage: dump_h4.py <out dir> <tag> ..."""
import json, os, sys
from pathlib import Path, PureWindowsPath
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\asset-library')
import hidden_run
kit = Path(r'C:\Programming\GitHub\OpenH3M\.local\forge-compare\H4EK'); out = Path(sys.argv[1])
plan = kit / 'plan.json'
json.dump({'ops': [{'op': 'dump', 'tag': t, 'out': str(out / (PureWindowsPath(t).name + '.txt'))} for t in sys.argv[2:]]}, open(plan, 'w'))
e = os.environ.copy(); e['TEMP'] = e['TMP'] = str(kit / 'temp')
rc, text = hidden_run.run([str(kit / 'bin' / 'TagEdit.exe'), str(kit), str(plan)], str(kit), str(kit / 'run.log'), timeout=1800, env=e)
print(rc, 'TAGEDIT_OK' in text, text[-400:])
