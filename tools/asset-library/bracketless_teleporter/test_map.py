r"""Throwaway MCC-format test cache for the bracketless teleporters: a copy of stock Sandbox whose three Forge
teleporter menu rows point at the bracketless crates (stock Sandbox untouched). Mirrors ..\test_map.py.
  python test_map.py scenario | build"""
import json, re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); import kit
B = chr(92); wp = lambda *p: B.join(p)
SCN = wp('levels', 'test', 'bracketless_test', 'bracketless_test'); SRC = wp('levels', 'dlc', 'sandbox', 'sandbox.scenario')
R = wp('objects', 'multi', 'bracketless_teleporter'); W = kit.WORK / 'bracketless'
ROWS = [(0, wp('objects', 'multi', 'teleporter_sender', 'teleporter_sender.crate'), wp(R, 'bracketless_sender.crate')),
        (1, wp('objects', 'multi', 'teleporter_reciever', 'teleporter_reciever.crate'), wp(R, 'bracketless_receiver.crate')),
        (2, wp('objects', 'multi', 'teleporter_2way', 'teleporter_2way.crate'), wp(R, 'bracketless_2way.crate'))]
def scenario():
    stock = kit.dump(SRC).read_text().splitlines(); S = SCN + '.scenario'
    ops = [{'op': 'copy', 'from': SRC, 'to': S, 'overwrite': True}]
    for i, old, new in ROWS:
        line = next(l for l in stock if l.startswith('Block:mv teleporters palette[%d]/name\t' % i)); assert line.split('\t')[2] == old, line
        ops.append({'op': 'set', 'tag': S, 'field': 'Block:mv teleporters palette[%d]/name' % i, 'value': new})
    LM = wp('levels', 'test', 'bracketless_test', 'bracketless_test_lightmap.scenario_lightmap')
    ops += [{'op': 'copy', 'from': wp('levels', 'dlc', 'sandbox', 'sandbox_faux_lightmap.scenario_lightmap'), 'to': LM, 'overwrite': True},
            {'op': 'clear', 'tag': LM, 'block': 'Block:per-vertex lightmap BSPs'},
            {'op': 'set', 'tag': S, 'field': 'new lightmaps', 'value': LM},
            {'op': 'clear', 'tag': S, 'block': 'Block:scenario resources'}]
    for b in ('Block:scripts', 'Block:globals', 'Block:source files', 'Block:hs syntax datums'): ops.append({'op': 'clear', 'tag': S, 'block': b})
    print(kit.edit(ops, 'bt-scenario')[-200:])
def build():
    rc, out = kit.htool('build-cache-file', SCN, 'pc', log=W / 'build-pc.log', timeout=3600, exe='tool_fast.exe')
    cache = kit.KIT / 'maps' / 'bracketless_test.map'
    errors = [l.strip() for l in out.splitlines() if re.search(r'\b(ERROR|FATAL|EXCEPTION)\b', l)]
    print(rc, cache.exists(), cache.stat().st_size if cache.exists() else 0); print('\n'.join(errors[:30]))
    print('\n'.join(l.strip() for l in out.splitlines() if 'bracketless' in l)[:3000])
if __name__ == '__main__': {'scenario': scenario, 'build': build}[sys.argv[1]]()
