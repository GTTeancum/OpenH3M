"""Forge menu names for Awash's converted pieces, taken from each source game's own authored English (user 2026-12-02:
the Forge Island building pieces and the H2A pieces showed blank names in the Forge menu).
  H2A pieces (pieces.txt, and the grid): the H2A kit's Awash scenario (levels\\sway\\ca_forge_skybox03) map variant palette
      gives each object's display-name string ID; the H2A kit's ui\\strings\\forge gives its English.
  Halo 4 Forge Island pieces (pieces-fi.txt): the same from the H4EK's dlc_forge_island scenario and ui\\strings\\forge.
Both read through each kit's own ManagedBlam (TagEdit compiled against it, run hidden); the English text is read from the
string list's data block at the offsets the tag stores. Output: data\\levels\\test\\awash\\strings\\awash_forge.txt (the
format `tool strings` reads; one line per piece: <piece name> = "<English>"), built into
levels\\test\\awash\\strings\\awash_forge.multilingual_unicode_string_list, which the scenario references as its custom
object names (gameplay.py). Report: .local\\awash\\forge-names.json. Usage: forge_names.py"""
import json, os, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, r'C:\Programming\GitHub\OpenH3M\tools\asset-library')
import hidden_run
B = chr(92); wp = lambda *p: B.join(p)
R = Path(r'C:\Programming\GitHub\OpenH3M'); W = R / '.local' / 'awash'; K = R / '.local' / 'h3ek-source'
KITS = {'h2a': (R / '.local' / 'h2a' / 'kit', wp('levels', 'sway', 'ca_forge_skybox03', 'ca_forge_skybox03.scenario')),
        'h4': (R / '.local' / 'forge-compare' / 'H4EK', wp('levels', 'dlc', 'dlc_forge_island', 'dlc_forge_island.scenario'))}
STRINGS = wp('ui', 'strings', 'forge.multilingual_unicode_string_list')


def dump(kit, tag, out):
    plan = kit / 'plan.json'
    json.dump({'ops': [{'op': 'dump', 'tag': tag, 'out': str(out)}]}, open(plan, 'w'))
    e = os.environ.copy(); e['TEMP'] = e['TMP'] = str(kit / 'temp'); (kit / 'temp').mkdir(exist_ok=True)
    rc, text = hidden_run.run([str(kit / 'bin' / 'TagEdit.exe'), str(kit), str(plan)], str(kit), str(kit / 'run.log'), timeout=900, env=e)
    if rc != 0 or 'TAGEDIT_OK' not in text: raise SystemExit(f'TagEdit failed on {tag}: {text[-500:]}')
    plan.unlink()
    return out.read_text(encoding='utf-8')


def english(kit, text):
    """string ID -> English, from the string list's dump and its raw tag file (data block located by its offsets)."""
    ids = {int(m[1]): m[2].strip() for m in re.finditer(r'string references\[(\d+)\]/string id\t\w+\t(.*)', text)}
    off = {int(m[1]): int(m[2]) for m in re.finditer(r'string references\[(\d+)\]/english offset\t\w+\t(-?\d+)', text)}
    raw = (kit / 'tags' / STRINGS).read_bytes()
    offs = sorted({o for o in off.values() if o > 0})
    base = next(b for b in range(len(raw) - offs[-1]) if all(raw[b + o - 1] == 0 for o in offs))
    return {sid: raw[base + off[i]:raw.index(b'\0', base + off[i])].decode('utf-8') for i, sid in ids.items() if off.get(i, -1) >= 0}


def palette(text):
    """object file name (no extension) -> display-name string ID, from the scenario's map variant palettes."""
    lines = text.split('\n'); result = {}
    for i, l in enumerate(lines):
        m = re.match(r'(.*/Block:variants\[\d+\])/object\t\w+\t.*?([a-z0-9_]+)\.(crate|scenery|block)$', l.strip())
        if m:
            dn = next((x.split('\t')[2].strip() for x in lines[max(0, i - 3):i] if x.startswith(m[1] + '/display name')), '')
            if dn: result[m[2]] = dn
    return result


names, report = {}, {}
for key, (kit, scenario) in KITS.items():
    eng = english(kit, dump(kit, STRINGS, W / 'temp' / f'{key}_forge_strings.txt'))
    pal = palette(dump(kit, scenario, W / 'temp' / f'{key}_scenario.txt'))
    (W / 'temp' / f'{key}_forge_strings.txt').unlink(); (W / 'temp' / f'{key}_scenario.txt').unlink()
    report[key] = {'palette_entries': len(pal), 'strings': len(eng)}
    # objects not in that scenario's palette whose authored string is known: the grid (H2A ff_grid = "Grid")
    pal.update({obj: sid for obj, sid in {'h2a': {'fw_grid': 'ff_grid'}, 'h4': {}}[key].items() if obj not in pal})
    names[key] = {obj: (sid, eng.get(sid)) for obj, sid in pal.items()}
pieces = {}
for line in (W / 'pieces.txt').read_text().splitlines():
    if line.strip():
        model, _, name = line.split(';')[:3]; pieces[name] = ('h2a', model.split(B)[-1].rsplit('.', 1)[0])
for line in (W / 'pieces-fi.txt').read_text().splitlines():
    if line.strip():
        model, _, name = line.split(';')[:3]; pieces[name] = ('h4', model.split(B)[-1].rsplit('.', 1)[0])
out, missing = {}, []
for name, (key, obj) in pieces.items():
    sid, text = names[key].get(obj, (None, None))
    if text: out[name] = {'source': key, 'object': obj, 'string_id': sid, 'english': text}
    else: missing.append(f'{name} ({obj})')
# Forge World-sized copies (fit_pieces.py): the source piece's name plus the size
for n in (W / 'pieces-fw.txt').read_text().split():
    s = out[n[:-3]]; out[n] = {**s, 'english': s['english'] + ' (Reach Size)'}
report['pieces'] = out; report['missing'] = missing
(W / 'forge-names.json').write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding='utf-8')
d = K / 'data' / 'levels' / 'test' / 'awash' / 'strings'; d.mkdir(parents=True, exist_ok=True)
# Impact's own structures on Awash's menu (2026-12-22, forge_palette.py): their names from Impacted's string list
imp = (K / 'data/levels/test/impact/strings/impact_forge.txt').read_text(encoding='utf-16')
for n, e in re.findall(r'^(bonanza_\w+) = "(.*)"', imp, re.M): out[n] = {'source': 'impact', 'english': e}
body = '[Strings]\r\n' + ''.join(f'{n} = "{v["english"]}"\r\n' for n, v in out.items())
(d / 'awash_forge.txt').write_bytes(b'\xff\xfe' + body.encode('utf-16-le'))
print(len(out), 'named;', len(missing), 'without a source name:', missing[:20], {k: v for k, v in report.items() if k in KITS})
