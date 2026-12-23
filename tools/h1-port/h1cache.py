"""Read a Halo 1 level out of a compiled MCC map file (cache version 13), in the shape h1tags.read gives for tag files, so
h1_level.py can use it unchanged. Made for Chiron TL-35 (Ludus, commissioned by Caleb; workshop 3052974050, its author's
approval confirmed by the user 2026-12-22), Chiron TL-34's nine rooms joined by hallways. Read only.
  open_map(path) -> Map;  Map.bsp() / .scenario() / .bitmap(name)
Found in that file: tag data at header +0x10, addresses based at 0x50000000; the BSP's own block at its file offset, and
all level vertices from 0x800 on: per material 56 bytes per vertex, then 20 bytes per vertex of lightmap data."""
import base64, struct


class Map:
    def __init__(self, path):
        self.d = open(path, 'rb').read(); self.tag_off = self.u(0x10)[0]; self.base = 0x50000000
        if self.d[:4] != b'daeh' or self.u(4)[0] != 13: raise ValueError('not an MCC Halo 1 map')
        arr, scn, _, n = self.u(self.tag_off, 4); self.tags = []
        for i in range(n):
            o = self.at(arr) + 32 * i
            self.tags.append((self.d[o:o + 4][::-1].decode('latin1'), self.text(self.u(o + 16)[0]), self.u(o + 20)[0], self.u(o + 24)[0]))
        self.scnr = self.at(next(t for t in self.tags if t[0] == 'scnr')[2])
        n, p = self.u(self.scnr + 0x5A4, 2)
        if n != 1: raise ValueError('expected one level section')
        self.bsp_off, self.bsp_size, self.bsp_adr = self.u(self.at(p), 3)
    def u(self, o, n=1): return struct.unpack_from('<%dI' % n, self.d, o)
    def i(self, o, n=1): return struct.unpack_from('<%di' % n, self.d, o)
    def f(self, o, n=1): return struct.unpack_from('<%df' % n, self.d, o)
    def at(self, p): return p - self.base + self.tag_off
    def text(self, p):
        o = self.at(p); return self.d[o:self.d.index(b'\0', o)].decode('latin1')
    def b(self, p):
        if not self.bsp_adr <= p < self.bsp_adr + self.bsp_size: raise ValueError('address outside the level block')
        return p - self.bsp_adr + self.bsp_off
    def block(self, o, size, fn=None):
        n, p = self.u(o, 2); return [(fn or self.b)(p) + size * k for k in range(n)] if n else []
    def ref(self, o):
        g = self.d[o:o + 4][::-1].decode('latin1'); p = self.u(o + 4)[0]
        return dict(path=self.text(p) if p else '', **{'group name': g})

    def bsp(self):
        R = self.b(self.u(self.bsp_off)[0]); h = lambda o: struct.unpack_from('<h', self.d, o)[0]
        out = {'lightmaps bitmap': self.ref(R), 'surfaces': [], 'lightmaps': []}
        for k, a in enumerate(('x', 'y', 'z')):
            lo, hi = self.f(R + 200 + 8 * k, 2); out['world bounds ' + a] = dict(Min=lo, Max=hi)
        for o in self.block(R + 248, 6): out['surfaces'].append({'vertex%d index' % j: v for j, v in enumerate(struct.unpack_from('<3H', self.d, o))})
        for L in self.block(R + 260, 32):
            mats = []
            for m in self.block(L + 20, 256):
                n, n2, off = self.u(m + 180)[0], self.u(m + 200)[0], 0x800 + self.u(m + 184)[0]
                lit = h(L) >= 0
                mats.append({'shader': self.ref(m), 'shader permutation': h(m + 16), 'surfaces': self.i(m + 20)[0], 'surface count': self.i(m + 24)[0],
                             'vertex count': n, 'vertex count_1': n if lit else n2,
                             'uncompressed vertices': {'encoded': base64.b64encode(self.d[off:off + (76 if lit else 56) * n])}})
            out['lightmaps'].append({'bitmap': h(L), 'materials': mats})
        c, = self.block(R + 176, 96)
        out['collision materials'] = [{'shader': self.ref(o)} for o in self.block(R + 164, 20)]
        out['collision bsp'] = [{
            'planes': [{'plane': self.f(o, 4)} for o in self.block(c + 12, 16)],
            'surfaces': [dict(zip(('plane', 'first edge', 'flags', 'breakable', 'material'), struct.unpack_from('<iiBBh', self.d, o))) for o in self.block(c + 60, 12)],
            'edges': [dict(zip(('start vertex', 'end vertex', 'forward edge', 'reverse edge', 'left surface', 'right surface'), self.i(o, 6))) for o in self.block(c + 72, 24)],
            'vertices': [{'point': self.f(o, 3)} for o in self.block(c + 84, 16)]}]
        return out

    def scenario(self):
        h = lambda o: struct.unpack_from('<h', self.d, o)[0]
        return {'netgame flags': [{'position': self.f(o, 3), 'facing': self.f(o + 12)[0], 'type': {'value': h(o + 16)}, 'usage id': h(o + 18)}
                                  for o in self.block(self.scnr + 888, 148, self.at)],
                'netgame equipment': [{'spawn time': h(o + 14), 'position': self.f(o + 64, 3), 'facing': self.f(o + 76)[0], 'item collection': self.ref(o + 80)}
                                      for o in self.block(self.scnr + 900, 144, self.at)],
                'scenery palette': [], 'scenery': [],   # TL-35 has no teleporters
                'player starting locations': [dict(position=self.f(o, 3), facing=self.f(o + 12)[0], **{'team index': struct.unpack_from('<h', self.d, o + 16)[0]})
                                              for o in self.block(self.scnr + 852, 52, self.at)]}

    def bitmap(self, name):
        r = self.at(next(t for t in self.tags if t[0] == 'bitm' and t[1] == name)[2]); out = []; raw = b''
        for o in self.block(r + 96, 48, self.at):
            w, hh = struct.unpack_from('<2H', self.d, o + 4); fmt = struct.unpack_from('<h', self.d, o + 12)[0]
            fl = struct.unpack_from('<H', self.d, o + 14)[0]; off, size = self.u(o + 24, 2)
            if fl & 0x100: raise ValueError('pixels in a shared file')
            out.append({'width': w, 'height': hh, 'format': {'value': fmt}, 'pixel data offset': len(raw)}); raw += self.d[off:off + size]
        return {'bitmaps': out, 'processed pixel data': {'encoded': base64.b64encode(raw)}, 'compressed color plate data': None}


TL35 = r'D:\SteamLibrary\steamapps\workshop\content\976730\3052974050\maps\chiron_connected.map'   # read only


def install(h1tags, prefix='chiron_connected', path=TL35):
    """Make h1tags.read serve this map's level, scenario and lightmap under `prefix`."""
    m = Map(path); d = m.bsp(); s = m.scenario(); lm = d['lightmaps bitmap']['path']; tag_read = h1tags.read
    def read(rel):
        if rel == prefix + '.scenario_structure_bsp': return {'Data': d}
        if rel == prefix + '.scenario': return {'Data': s}
        if rel == lm + '.bitmap': return {'Data': m.bitmap(lm)}
        return tag_read(rel)
    h1tags.read = read; return m
