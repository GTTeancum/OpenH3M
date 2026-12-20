"""Two-BSP world with Halo 3 gameplay assets and Gulch's Reach architecture."""
import struct
import xml.etree.ElementTree as ET
from assemble_scenario import field, stage

CATEGORIES = ('Vehicle', 'Weapon', 'Equipment', 'Scenery', 'Teleporter', 'Goal', 'Spawner')


def configure(i):
    s = i.source
    root = next(t['offset'] for t in s.tags.values() if t['group'] == 'scnr')
    name = next(s.name(n) for n,t in s.tags.items() if t['group'] == 'scnr')
    if name != r'levels\multi\forge_halo\forge_halo':
        raise ValueError('Sandbox conversion profile requires the identified Forge World source')
    schema = ET.parse(i.reference / 'mcc/scnr.xml').getroot()
    # Source currently has no gameplay-object placements. Fail rather than
    # silently discard newly authored loadouts on a future Workshop update.
    for label in ('Weapons', 'Vehicles', 'Equipment', 'Crates', 'Bipeds', 'Squads', 'Scripts'):
        if s.u(root + int(field(schema,label).get('offset'),0)):
            raise ValueError('Forge World policy requires review of placed ' + label)
    zone = next(t['offset'] for t in s.tags.values() if t['group'] == 'zone')
    zs = ET.parse(i.reference / 'mcc/zone.xml').getroot()
    f = field(zs, 'Zone Set Zone Usage')
    rows = s.block(zone + int(f.get('offset'),0),36)
    if len(rows) != 1 or s.unpack('8I',rows[0]+4) != (0,3,3,0,0,0,0,0xffffffff):
        raise ValueError('Forge World must use one zone with both BSPs always active')
    i.materials.resize_blend_maps = True
    i.materials.preserve_normal_mips = True
    # Source cliff detail and stock Last Resort cliff detail both have ten
    # authored levels. Keeping only the base exaggerates high-frequency detail.
    i.materials.preserve_bc_mip_names = {
        r'levels\multi\forge_halo\bitmaps\forge_halo_cliff_detail_detail'}
    i.materials.forge_world_sky = True
    i.materials.bitmap_size_overrides = {}
    for index, tag in s.tags.items():
        if tag['group'] == 'bitm':
            info = i.materials.bitmaps.info(index)
            if len(info) == 1 and info[0]['mips'] == 1 and max(info[0]['width'], info[0]['height']) <= 1024:
                i.materials.bitmap_size_overrides[s.name(index)] = 1024
    i.stock_forge_palette = True
    i.always_loaded_bsps = True
    i.materials.opaque_prototype = r'objects\vehicles\scorpion\shaders\scorpion_guts'
    return {'forge_palette':'Stock Halo 3 gameplay/utilities with Reach Forerunner scenery (human exception 2026-10-22)',
            'custom_forge_objects':'Only original Reach Forerunner architecture retained; unrelated custom objects excluded',
            'weapons_vehicles':'Stock Halo 3 only; no placed source weapons or vehicles',
            'environment':'Authored two-BSP geometry, lighting, water and effects retained',
            'source_palette_counts': {cat:s.u(root+int(field(schema,'Map Variant '+cat+' Palette').get('offset'),0)) for cat in CATEGORIES}}


def stage_stock_palette(i):
    c,b = i.registry.cache,i.builder
    root = next(t['offset'] for t in c.tags.values() if t['group']=='scnr')
    ds = ET.parse(i.reference/'plugins/scnr.xml').getroot()
    arrays = {}
    for cat in CATEGORIES:
        name = 'Map Variant '+cat+' Palette'
        f = field(ds,name);stride=int(f.get('elementSize'),0)
        rows = c.block(root+int(f.get('offset'),0),stride)
        arrays[name] = len(rows), b''.join(c.data[r:r+stride] for r in rows)
    if getattr(i, 'stock_forge_donor_maps', None):
        from stock_forge_palette import assemble
        arrays, i.stock_forge_report = assemble(i, i.stock_forge_donor_maps)
    if getattr(i, 'gulch_partition', None):
        from forge_reach_scenery import scenery_array
        arrays['Map Variant Scenery Palette'] = scenery_array(i)
    # User 2026-11-29 (Headlong): CE Magnum and Reach DMR as Forge-only items; 2026-12-01: the ODST Destiny Awaits
    # poster as a Forge scenery item. The objects are already native 360 tags in the basis map (ported into a private
    # copy of the slot map with Inject360); each gets one more Forge row, cloned from a stock row of the same category
    # (its limit, price and flags), pointing at the new object with its own display name. Nothing is placed on the
    # map and no stock row is changed.
    jobs = [(e, 'Map Variant Weapon Palette', 'weap') for e in (getattr(i, 'forge_extra_weapons', None) or [])]
    jobs += [(e, 'Map Variant Scenery Palette', 'bloc') for e in (getattr(i, 'forge_extra_scenery', None) or [])]
    # Halo 1 bundle, 2026-12-18: the object may be scenery (the CE wall teleporter of the Chiron and Boarding Action ports);
    # its row is cloned from the stock crate teleporter LIKE
    jobs += [(e, 'Map Variant Teleporter Palette', ('scen', 'bloc')) for e in (getattr(i, 'forge_extra_teleporters', None) or [])]
    if jobs:
        import struct
        from forge_scenery_labels import stage_label_text
        labels = {}; report = []
        def find(group, tag_name):
            for k, t in c.tags.items():
                if t['group'] in (group if isinstance(group, tuple) else (group,)) and c.name(k) == tag_name: return (t['salt'] << 16) | k
            raise ValueError('Forge extra object is not in the basis map: ' + str(group) + ' ' + tag_name)
        for (tag_name, like, key, label), name, group in jobs:
            stride = int(field(ds, name).get('elementSize'), 0)
            if stride != 48: raise ValueError('unexpected Forge palette row size %d for %s' % (stride, name))
            count, payload = arrays[name]; payload = bytearray(payload)
            datum, like_datum = find(group, tag_name), find(group[-1] if isinstance(group, tuple) else group, like)
            rows = [payload[o:o+48] for o in range(0, len(payload), 48) if struct.unpack_from('>I', payload, o+12)[0] == like_datum]
            if not rows: raise ValueError('Forge extra object: no stock row for ' + like)
            row = bytearray(rows[0]); sid = i.target_strings.id_for_text(key)
            struct.pack_into('>I', row, 12, datum); struct.pack_into('>I', row, 16, sid)
            labels[sid] = label.encode('utf8') + b'\0'; payload += row
            arrays[name] = (count + 1, bytes(payload))
            report.append(dict(category=name, object=tag_name, row_cloned_from=like, label_key=key, label=label, datum=hex(datum)))
        stage_label_text(i.registry, labels)
        i.forge_extra_report = report
    # Halo 1 bundle prototype (2026-12-18): raise named rows' limits (--forge-limit LEAF=N); prices and flags unchanged
    limits = getattr(i, 'forge_limits', None) or {}
    if limits:
        import struct
        raised = []
        for name, (count, payload) in list(arrays.items()):
            payload = bytearray(payload)
            for o in range(0, len(payload), 48):
                datum = struct.unpack_from('>I', payload, o+12)[0]
                if datum == 0xFFFFFFFF: continue
                leaf = (c.name(datum & 65535) or '').split('\\')[-1]
                if leaf in limits:
                    old_limit = struct.unpack_from('>i', payload, o+20)[0]
                    if limits[leaf] > old_limit:
                        struct.pack_into('>i', payload, o+20, limits[leaf]); raised.append((leaf, old_limit, limits[leaf]))
            arrays[name] = (count, bytes(payload))
        missing = set(limits) - {r[0] for r in raised}
        print('forge limits raised:', raised, 'unchanged:', sorted(missing), flush=True)
        i.forge_limit_report = raised
    stage(b,{'arrays':arrays,'unresolved':[]},ds)
    # Preserve actual native Forge budget, rather than the MCC expanded budget.
    for f in ds:
        if 'budget' in f.get('name','').lower() and f.tag.lower()=='float32':
            at=int(f.get('offset'),0)
            native = c.unpack('f',root+at)[0]
            extra = float(getattr(i, 'forge_budget_extra', 0) or 0)
            b.put(i.registry.address(root+at),'f',native+extra)
            i.forge_budget_report = dict(field=f.get('name'), native=native, extra=extra)
            print('forge budget:', f.get('name'), native, '+', extra, flush=True)
    return {name:count for name,(count,_) in arrays.items()}


def finalize_residency(i, expected=None):
    """Publish one always-active BSP manifest per converted BSP after resource-ID compaction.

    Every BSP shares the same conservative union of resident resources. Bitsets
    reference the same resources; payloads are not copied or imported twice.
    No streaming-zone transitions are supported by this restricted profile.
    Forge World: two BSPs over Sandbox (expected=2). The four-cube prototype
    (2026-12-18, --always-loaded-bsps): any count over a one-BSP basis.
    """
    r,b,c = i.registry,i.builder,i.registry.cache
    n=len(i.converted_bsps)
    if expected is not None and n!=expected:
        raise ValueError('Expected %d BSPs, converted %d' % (expected, n))
    if not 1<=n<=32:
        raise ValueError('Always-loaded BSP count outside 1..32: %d' % n)
    mask=(1<<n)-1
    schema=ET.parse(i.reference/'plugins/zone.xml').getroot()
    for name in ('Static BSP Zone Manifests','Dynamic BSP Zone Manifests'):
        f=field(schema,name);at=r.address(r.zone+int(f.get('offset'),0))
        count,pointer=struct.unpack('>II',b.read(at,8))
        if count!=1:raise ValueError('Expected one original basis manifest')
        payload=b.read(pointer,120)
        b.put(at,'III',n,b.alloc(payload*n),0)
    f=field(schema,'Zone Set Zone Usage');at=r.address(r.zone+int(f.get('offset'),0))
    count,pointer=struct.unpack('>II',b.read(at,8))
    if count!=1:raise ValueError('Expected one basis zone')
    b.put(pointer+8,'II',mask,mask)
    return {'bsp_count':n,'active_mask':mask,'policy':'Shared conservative residency union; no resource payload duplication'}
