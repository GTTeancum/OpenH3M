r"""List the HREK tags a set of extracted tags references that are not extracted yet (one pass of a dependency closure).
Tag references inside HREK tag files carry the referenced tag's path as a plain string; every such string that names a
file in the HREK archive and is missing from the kit folder is printed (archive path form, tags\...).
Usage: kit_deps.py <archive listing (7z l -ba)> <kit tags folder> <start folder under tags> [skip extensions,...]"""
import re, sys
from pathlib import Path

listing, tags, start = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
skip = set(sys.argv[4].split(',')) if len(sys.argv) > 4 else set()
archive = {}
for line in open(listing, encoding='utf-8', errors='replace'):
    p = line.rstrip('\n').split()[-1] if line.strip() else ''
    if p.lower().startswith('tags\\') and '.' in p.rsplit('\\', 1)[-1]:
        stem, ext = p[5:].rsplit('.', 1)
        archive.setdefault(stem.lower(), []).append((ext, p))
seen, todo, missing = set(), [p for p in (tags / start).rglob('*') if p.is_file()], set()
# a reference is stored as <4-char group><path><4-char block tag> run together (e.g. "mtib" + path + "lbgt"), so a path
# is matched from a known top folder and cut at the longest prefix that names a tag in the archive
rx = re.compile(rb'(?:levels|objects|shaders|fx|sound|globals|ui|multiplayer|camera|effects|cinematics|rasterizer)\\[a-z0-9_\\ \-\.]{2,250}')
while todo:
    f = todo.pop()
    if f in seen:
        continue
    seen.add(f)
    data = f.read_bytes()
    for m in rx.finditer(data.lower()):
        s = m.group(0).decode('latin-1')
        hit = next((s[:n] for n in range(len(s), 3, -1) if s[:n] in archive), None)
        if hit is None:
            continue
        for ext, p in archive[hit]:
            if ext in skip:
                continue
            local = tags / p[5:]
            if local.exists():
                if local not in seen:
                    todo.append(local)
            else:
                missing.add(p)
for p in sorted(missing):
    print(p)
