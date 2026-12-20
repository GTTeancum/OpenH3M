"""Forge menu names for Impact's pieces, from the source game's own authored English (as tools\\awash-port\\forge_names.py).
  Impact's own pieces (pieces.txt): Impact's scenario (H4EK levels\\multi\\ca_forge_bonanza) map variant palettes give each
      object's display-name string ID; the H4EK's ui\\strings\\forge gives its English (read with the kit's own ManagedBlam)
  the reused Forge Island building pieces and the grid: the names Awash publishes (.local\\awash\\forge-names.json)
Writes data\\levels\\test\\impact\\strings\\impact_forge.txt (`tool strings` format) and builds it with `tool strings`
into levels\\test\\impact\\strings\\impact_forge.multilingual_unicode_string_list (the scenario's custom object names,
scenario.py). Report: .local\\impact\\forge-names.json. Usage: forge_names.py"""
import json, os, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\awash-port')
B = chr(92); wp = lambda *p: B.join(p)
R = Path(r'C:\Programming\GitHub\OpenH3M'); W = R / '.local' / 'impact'; K = R / '.local' / 'h3ek-source'
KIT = R / '.local' / 'forge-compare' / 'H4EK'
import importlib.util
spec = importlib.util.spec_from_file_location('afn_funcs', str(R / 'tools' / 'awash-port' / 'forge_names.py'))
src = (R / 'tools' / 'awash-port' / 'forge_names.py').read_text()
ns = {}; exec(src.split('\nnames, report = {}, {}')[0], ns)          # dump() and english() only (the script body is not run)
dump, english = ns['dump'], ns['english']
STRINGS = wp('ui', 'strings', 'forge.multilingual_unicode_string_list')
if not (KIT / 'tags' / STRINGS).exists():
    subprocess.run([r'C:\Program Files\7-Zip\7z.exe', 'x', '-y', r'Z:\SteamLibrary\steamapps\common\H4EK\H4EK.7z', f'-o{KIT}', 'tags' + B + STRINGS], capture_output=True)
(W / 'temp').mkdir(exist_ok=True)
eng = english(KIT, dump(KIT, STRINGS, W / 'temp' / 'h4_forge_strings.txt'))
text = (W / 'temp' / 'ca_forge_bonanza.scenario.txt').read_text(encoding='utf-8')
lines = text.split('\n'); pal = {}
for i, l in enumerate(lines):
    m = re.match(r'(.*/Block:variants\[\d+\])/object\t\w+\t.*?([a-z0-9_]+)\.[a-z_]+$', l.strip())
    if m:
        dn = next((x.split('\t')[2].strip() for x in lines[max(0, i - 3):i] if x.startswith(m[1] + '/display name')), '')
        # an entry with one item names the entry, not the item (sc_camping_stool, sc_street_cone, sc_folding_chair)
        if not dn:
            e = m[1].rsplit('/Block:variants', 1)[0]
            dn = next((x.split('	')[2].strip() for x in lines if x.startswith(e + '/name	')), '')
        if dn: pal[m[2]] = dn
out, missing = {}, []
for line in (W / 'pieces.txt').read_text().splitlines():
    if not line.strip(): continue
    model, _, name = line.split(';')[:3]; obj = model.split(B)[-1].rsplit('.', 1)[0]
    sid = pal.get(obj); txt = eng.get(sid) if sid else None
    if txt: out[name] = {'source': 'h4 ca_forge_bonanza', 'object': obj, 'string_id': sid, 'english': txt}
    else: missing.append(f'{name} ({obj})')
awash = json.loads((R / '.local' / 'awash' / 'forge-names.json').read_text(encoding='utf-8'))['pieces']
for name, v in awash.items():
    if name.startswith('fi_') or name == 'grid': out[name] = v
# (Impact's two asteroids were Forge objects named here from 2026-12-11; since 2026-12-12 they are fixed map scenery, not on
# the menu, so they have no menu text)
(W / 'forge-names.json').write_text(json.dumps({'pieces': out, 'missing': missing}, indent=1, ensure_ascii=False), encoding='utf-8')
d = K / 'data' / 'levels' / 'test' / 'impact' / 'strings'; d.mkdir(parents=True, exist_ok=True)
body = '[Strings]\r\n' + ''.join(f'{n} = "{v["english"]}"\r\n' for n, v in out.items())
(d / 'impact_forge.txt').write_bytes(b'\xff\xfe' + body.encode('utf-16-le'))
env = dict(os.environ); env['TEMP'] = env['TMP'] = str(K / 'temp')
r = subprocess.run([str(K / 'tool.exe'), 'strings', wp('levels', 'test', 'impact', 'strings')], cwd=K, env=env, stdin=subprocess.DEVNULL,
                   capture_output=True, creationflags=0x08000000)
print('tool strings rc', r.returncode, (K / 'tags' / 'levels' / 'test' / 'impact' / 'strings' / 'impact_forge.multilingual_unicode_string_list').exists())
print(len(out), 'named;', len(missing), 'without a source name:', missing)
