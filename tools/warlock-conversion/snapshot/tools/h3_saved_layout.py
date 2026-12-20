"""Original Halo 3 v12 uncompressed saved-layout BLF writer.

Layout follows Blam-Network/blf's 12070 scenario_map_variant and saved_game_files.
Retail quotas contain salted tag datums, unlike MCC v13 palette coordinates.
Keeping the uncompressed mapv also avoids re-quantizing authored geometry.
"""
import math
import struct


def chunk(signature,major,minor,body):
    return struct.pack('>4sIHH',signature,len(body)+12,major,minor)+body


def fixed(value,size,wide=False):
    data=value.encode('utf-16-be' if wide else 'utf-8')
    if len(data)>=size or '\0' in value:
        raise ValueError('Saved-layout text exceeds native capacity')
    return data+bytes(size-len(data))


def metadata(v):
    h=bytearray(0xf8)
    struct.pack_into('>Q',h,0,v['unique_id'])
    h[8:40]=fixed(v['name'],32,True)
    h[40:168]=fixed(v['description'],128)
    h[168:184]=fixed('Bungie',16)
    # Mythic XEX 0x821F9558 classifies 1..9 as game variants, 10 as
    # usermap. The external 12070 constants incorrectly duplicate CTF/Slayer.
    struct.pack_into('>i',h,184,10)
    struct.pack_into('>QQQ',h,192,0,0xe090,v['date'])
    struct.pack_into('>IiiIih',h,216,0,-1,v['map_id'],0,-1,-1)
    return bytes(h)


# The game keeps one quota per Forge menu row of the base map, in the order of the scenario's map variant palettes
# vehicles, weapons, equipment, scenery, teleporters, spawners, goals (scnr +0x1e8 + 12*k for k = 0,1,2,3,4,6,5), and reads
# each quota's run-time minimum/maximum by that position. Found 2026-12-11 from a layout the game re-saved on Impacted:
# its 242 quotas followed that order exactly. A table in any other order loads, but after the first edit the game gives
# each menu row the run-time limits of whatever quota sat at its position (Relay's Warthog row took a piece's 12, capped
# at 2; its Magnum row the arena walls' 9) and charges them to the budget.
GAME_ORDER = (0, 1, 2, 3, 4, 6, 5)


def native_quotas(cache, root, quotas, objects):
    """Return (quotas, objects) with one quota per menu row in the game's order, unused rows empty, and every object's
    quota index pointing at its row. cache: cache_reader.Cache of the base map; root: its scnr tag offset."""
    rows = []
    for k in GAME_ORDER:
        for row in cache.block(root + 0x1e8 + k * 12, 48):
            rows.append((cache.u(row + 12), cache.unpack('i', row + 20)[0], cache.unpack('f', row + 24)[0]))
    if len(rows) > 256:
        raise ValueError('Base map has more Forge menu rows than a saved layout holds')
    # the game keeps a row's maximum in one byte, taken modulo 256 from the menu (Installation 08's 300 became 44 and
    # dropped Cyanic's 45th large brace, 2026-12-11): a menu maximum outside 0..255 is a base-map fault
    for datum, maximum, price in rows:
        if datum != 0xFFFFFFFF and not 0 <= maximum <= 255:
            raise ValueError('Base map Forge menu maximum %d (item %#x) does not fit a saved layout' % (maximum, datum))
    at = {}
    for i, (datum, maximum, price) in enumerate(rows):
        if datum != 0xFFFFFFFF:
            at.setdefault(datum, []).append(i)
    full = [dict(datum=d, name='', count=0, maximum=m, price=p) for d, m, p in rows]
    remap = {}
    for old, q in enumerate(quotas):
        places = at.get(q['datum'], [])
        if not places:
            raise ValueError('Quota %s is not on the base map\'s Forge menu' % q['name'])
        if len({(rows[i][1], rows[i][2]) for i in places}) > 1:
            raise ValueError('Quota %s sits on two menu rows with different limits' % q['name'])
        i = places[0]
        if full[i]['count']:
            raise ValueError('Two quotas on one menu row: %s' % q['name'])
        if q['price'] != rows[i][2]:
            raise ValueError('Quota %s price differs from its menu row' % q['name'])
        if q['count'] > rows[i][1]:
            raise ValueError('%d of %s placed; the menu allows %d and the game would drop the rest' % (q['count'], q['name'], rows[i][1]))
        full[i] = dict(q, maximum=rows[i][1])
        remap[old] = i
    return full, [dict(o, quota=remap[o['quota']]) for o in objects]


def map_variant(v):
    objects,quotas=v['objects'],v['quotas']
    count=v['scenario_count']+len(objects)
    if count>640 or len(quotas)>256:
        raise ValueError('Native Forge object/quota capacity exceeded')
    body=bytearray(0xe090)
    body[:0xf8]=metadata(v)
    struct.pack_into('>4HI6fIffBB2xI',body,0xf8,12,v['scenario_count'],count,
                     len(quotas),v['map_id'],*v['bounds'],0,v['maximum_budget'],
                     v['spent_budget'],0,0,v['signature_hash'])
    # Empty runtime identifiers are NONE, never valid object zero.
    for index in range(640):
        at=0x130+index*84
        struct.pack_into('>iii',body,at+4,-1,-1,-1)
        struct.pack_into('>ihbb',body,at+52,-1,-1,-1,-1)
    for index in range(v['scenario_count']):
        struct.pack_into('>H',body,0x130+index*84,0x29) # Occupied, scenario, removed.
    # Kept scenario objects (2026-12-12, Impacted's fixed asteroids and facility): occupied and scenario-placed, not
    # removed, no quota (they are not on the Forge menu), at their scenario position, upright.
    for k in v.get('keep_scenario',()):
        if not 0<=k['slot']<v['scenario_count']: raise ValueError('Kept scenario object outside the scenario slots')
        at=0x130+k['slot']*84
        struct.pack_into('>H',body,at,0x09)
        struct.pack_into('>i9f',body,at+12,-1,*k['position'],1.0,0.0,0.0,0.0,0.0,1.0)
    for index,o in enumerate(objects,v['scenario_count']):
        at=0x130+index*84
        values=o['position']+list(o['forward'])+list(o['up'])+o['boundary']
        if not all(math.isfinite(x) for x in values):
            raise ValueError('Nonfinite layout geometry')
        if not 0<=o['quota']<len(quotas):
            raise ValueError('Placement has no native quota')
        struct.pack_into('>H',body,at,3)
        struct.pack_into('>i9f',body,at+12,o['quota'],*o['position'],*o['forward'],*o['up'])
        struct.pack_into('>HBbBBBB4f',body,at+60,o['engine_flags'],o['mp_flags'],
            o['team'],o['shared_storage'],o['spawn_time'],o['object_type'],o['shape'],*o['boundary'])
    struct.pack_into('>14h',body,0xd330,*v['type_starts'])
    for index,q in enumerate(quotas):
        struct.pack_into('>IBBBBf',body,0xd34c+index*12,q['datum'],0,q['count'],
                         q['count'],q['maximum'],q['price'])
    for index in range(len(quotas),256):
        struct.pack_into('>I',body,0xd34c+index*12,0xffffffff)
    struct.pack_into('>80i',body,0xdf4c,*([-1]*80))
    return bytes(body)


def write(v):
    data=chunk(b'_blf',1,2,b'\xff\xfe'+bytes(34))
    data+=chunk(b'chdr',9,2,struct.pack('>HH',12070,0)+metadata(v))
    data+=chunk(b'mapv',12,1,bytes(4)+map_variant(v)+bytes(4))
    data+=chunk(b'_eof',1,1,struct.pack('>IB',len(data),0))
    return data
