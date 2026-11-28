"""Read a Reach (HREK) shader's parameter values, including the constant-function values the kit's XML export leaves
out. Names and animated-parameter types come from the Reach kit's own tool (get-tag-field-value); the function data
(32 bytes each, 'adgt' chunks in the tag file, in parameter order) is decoded here: header (type byte, flags), then a
constant value as a float at byte 4 and 8, or a colour as B,G,R,A bytes at byte 4. Read-only.
Usage: reach_shader_values.py <tag path relative to the HREK tags folder> [struct name, default from the extension]"""
import json, struct, subprocess, sys
from pathlib import Path
KIT = Path(r'C:\Programming\GitHub\OpenH3M\.local\asset-kit-hrek')
rel = sys.argv[1]
struct_name = sys.argv[2] if len(sys.argv) > 2 else Path(rel).suffix.lstrip('.') + '_struct_definition'


def field(path):
    r = subprocess.run([str(KIT / 'tool.exe'), 'get-tag-field-value', rel, path], cwd=str(KIT), capture_output=True, text=True,
                       timeout=120, creationflags=0x08000000)
    lines = [l.strip() for l in r.stdout.split('\n') if l.strip()]
    return lines[-1] if lines else ''


data = (KIT / 'tags' / rel.replace('\\', '/')).read_bytes()
blobs = []
k = data.find(b'adgt')
while k >= 0:
    size = struct.unpack_from('<I', data, k + 8)[0]
    blobs.append(data[k + 12:k + 12 + size]); k = data.find(b'adgt', k + 4)
P = struct_name + '[0].render_method[0].parameters'
out = []; bi = 0
for i in range(64):
    name = field('%s[%d].parameter name' % (P, i))
    if not name or 'resolve' in name.lower() or 'available' in name.lower(): break
    ptype = field('%s[%d].parameter type' % (P, i)); bitmap = field('%s[%d].bitmap' % (P, i))
    entry = dict(name=name, type=ptype, bitmap=bitmap, animated=[])
    for j in range(8):
        t = field('%s[%d].animated parameters[%d].type' % (P, i, j))
        if not t or 'resolve' in t.lower() or 'available' in t.lower(): break
        b = blobs[bi] if bi < len(blobs) else b''; bi += 1
        v = dict(type=t, raw=b.hex())
        if len(b) >= 12:
            v['f'] = [round(x, 5) for x in struct.unpack_from('<ff', b, 4)]
            v['bgra'] = list(b[4:8])
        entry['animated'].append(v)
    out.append(entry)
print(json.dumps(out, indent=1))
print('blobs used', bi, 'of', len(blobs), file=sys.stderr)
