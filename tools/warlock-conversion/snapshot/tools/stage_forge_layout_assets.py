"""Add only the architectural dependencies used by supplied Reach layouts.

Existing palette indices remain stable. The output is a private candidate,
not an installation; shared map resources are imported once per base map.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path
from cache_reader import Cache
from cache_registry import CacheRegistry
from map_builder import MapBuilder
from tag_importer import TagImporter
from reach_forge_assets import ReachForgeAssets
from reach_forge_palette import ReachCache
from reach_forge_variant import read_variant
from forge_scenery_labels import stage_labels


UTILITIES = ('ff_light_', 'ff_man_cannon', 'ff_grav_lift', 'ff_teleporter')


def architecture(tag):
    return tag['name'].startswith('objects\\levels\\forge\\ff_') and not tag['name'].split('\\')[-1].startswith(UTILITIES)


def publish_residency(registry):
    """Mirror the new resource/tag union to both already-existing BSPs."""
    r = registry
    b,c = r.builder,r.cache
    manifests = list(c.block(r.manifest_field,120))
    if len(manifests)!=2:
        raise ValueError('Expected the accepted two-BSP Forge base')
    r.finalize()
    for field in (0,0x54,0x60):
        n,p = struct.unpack('>II',b.read(r.address(manifests[0]+field),8))
        union = bytearray(b.read(p,n*4))
        other = r.table(manifests[1]+field,4)
        union.extend(bytes(max(0,len(other)-len(union))))
        for j in range(0,len(other),4):
            struct.pack_into('>I',union,j,struct.unpack_from('>I',union,j)[0] |
                             struct.unpack_from('>I',other,j)[0])
        pointer = b.alloc(union)
        for row in manifests:
            b.put(r.address(row+field),'III',len(union)//4,pointer,0)
    b.put(r.address(manifests[1]+0x30),'I',c.u(manifests[1]+0x30)+r.added_bytes)


def build(args):
    # All generated artifacts are confined even if the CLI is invoked elsewhere.
    repository = Path(__file__).resolve().parents[4]
    for path in (args.output,args.report):
        if not path.resolve().is_relative_to(repository):
            raise ValueError('Output outside repository')
    if args.output.resolve()==args.basis.resolve():
        raise ValueError('Never overwrite the accepted basis')
    import capstone  # Must precede XEX loader's local module search.
    from build_scenario_checkpoint import resource_salt
    salt = resource_salt(args.xex)
    source = ReachCache(args.reach)
    mcc = Cache(args.mcc,True)
    b = MapBuilder(args.basis,args.reserve)   # --reserve (2026-12-11): new metadata counts in the file size
    a = None
    try:
        r = CacheRegistry(b,salt)
        r.reuse_identical_pages = args.reuse_pages
        recycled = r.recycle_old_tables() if args.reuse_pages else 0
        narrowed = {}
        if args.reuse_pages:
            # imported grayscale linear textures are stored as A8Y8, as narrow_gray_textures.py stored the basis's own,
            # so identical textures reuse the basis's pages; their bitmap rows are patched before finalize
            from narrow_gray_textures import narrow_new_resource
            plain_add = r.add_resource
            def add_resource(owner, type_name, resource):
                if type_name == 'bitmap_texture_interop_resource':
                    small = narrow_new_resource(resource['control'], resource['raw'])
                    if small:
                        resource = dict(resource, control=small[0], raw=small[1])
                        datum = plain_add(owner, type_name, resource)
                        narrowed[datum & 65535] = len(small[1]); return datum
                return plain_add(owner, type_name, resource)
            r.add_resource = add_resource
        bindings = {(x['group'],x['source']):(x['group'],int(x['datum'],16))
                    for x in json.loads(args.bindings.read_text())['tags']}
        i = TagImporter(mcc,r,bindings=bindings,disc_maps=args.disc)
        # stock tags an earlier add_stock_tags.py pass put into the basis are unnamed there (2026-12-12, Forge Cove's
        # opaque material prototype); its report gives their datums so the material importer finds them by name
        for path in args.tag_names or []:
            for x in json.loads(path.read_text())['added']:
                group,name = x['tag'].split(':',1)
                i.materials.target_names[(group,name)] = int(x['datum'],16)
        a = ReachForgeAssets(source,i,args.bridge,{r'maps\shared.map':str(args.shared)})
        palette = source.palette()
        wanted = {}
        for path in args.layout:
            for obj in read_variant(path.read_bytes())['objects']:
                tag = palette[obj['folder']][obj['item']]
                if architecture(tag):
                    wanted[tag['name']] = tag
        c = r.cache
        root = next(t['offset'] for t in c.tags.values() if t['group']=='scnr')
        inverse = {datum:name for (_,name),(_,datum) in i.resolved.items()}
        known = {}
        if args.known_names:
            for e in json.loads(args.known_names.read_text())['palette']:
                if e.get('name'): known[(e['kind'],e['index'],e['datum'],e['display_sid'])] = e['name']
        result,rows_by_kind = [],{}
        for kind in range(1,8):
            rows = list(c.block(root+0x1e8+(kind-1)*12,48))
            rows_by_kind[kind] = bytearray(b''.join(c.data[row:row+48] for row in rows))
            for index,row in enumerate(rows):
                datum = c.u(row+12)
                name = inverse.get(datum) or c.name(datum&65535)
                # a finished map's unnamed Forge World pieces (installed Forge Gulch, 2026-12-11): the menu label is the
                # piece's own name, so already-present pieces are not imported twice
                if not name:
                    label = i.target_strings.text(c.u(row+16)) if hasattr(i.target_strings,'text') else None
                    if label and label.startswith('ff_'): name = 'objects\\levels\\forge\\%s\\%s' % (label,label)
                # pieces an earlier staging run added are unnamed and labelled with Reach's display names (ramp_4x2):
                # --known-names gives their names (a palette manifest whose rows match on menu, row, item and label;
                # 2026-12-11, Hemorrhage on Forge Gulch after Chateau: sea stack and small rock were imported twice)
                if not name:
                    name = known.get((kind,index,datum,c.u(row+16)))
                result.append(dict(kind=kind,index=index,datum=datum,name=name,
                    group=c.tags[datum&65535]['group'],display_sid=c.u(row+16),
                    maximum=c.unpack('i',row+20)[0],price=c.unpack('f',row+24)[0]))
        existing = {p['name'] for p in result}
        labels = {}
        for name,tag in sorted(wanted.items()):
            if name in existing:
                continue
            group,datum = a.import_tag(tag['datum'])
            sid = a.translate_string(tag['display_sid'])
            labels[tag['display_sid']] = sid
            data = rows_by_kind[4]
            index = len(data)//48
            # Match the accepted native Forge pieces' 4-credit/50-instance
            # convention; keep the original 1,500-credit map budget unchanged.
            data.extend(struct.pack('>4sIIIIif',group.encode(),0,0,datum,sid,50,4.)+bytes(20))
            result.append(dict(kind=4,index=index,datum=datum,name=name,group=group,
                               display_sid=sid,maximum=50,price=4.))
        if labels:
            stage_labels(source,r,labels)
        data = rows_by_kind[4]
        b.put(r.address(root+0x20c),'III',len(data)//48,b.alloc(data),0)
        i.target_strings.stage()
        patched = 0
        for index in range(r.first_tag, len(r.tags)//8):
            group_index, _, address = struct.unpack_from('>HHI', r.tags, index*8)
            if not narrowed or c.groups[group_index] != 'bitm':
                continue
            n_rows, rows_at = struct.unpack('>II', b.read(address+0x60, 8))
            n_hw, hw_at = struct.unpack('>II', b.read(address+0x8C, 8))
            for k in range(min(n_rows, n_hw)):
                rid = struct.unpack('>I', b.read(hw_at+k*8, 4))[0] & 65535
                row = rows_at+k*0x30
                if rid in narrowed and struct.unpack('>H', b.read(row+0xC, 2))[0] == 11:
                    b.put(row+0xC, 'H', 3); b.put(row+0xE, 'H', 1); b.put(row+0x1C, 'I', narrowed[rid]); patched += 1
        if patched != len(narrowed):
            raise ValueError('narrowed %d texture resources but patched %d bitmap rows' % (len(narrowed), patched))
        publish_residency(r)
        payload = b.finish(salt)
        report = dict(basis=str(args.basis),basis_sha256=hashlib.sha256(args.basis.read_bytes()).hexdigest(),
            output=str(args.output),sha256=hashlib.sha256(payload).hexdigest(),bytes=len(payload),
            metadata_used=b.used,reused_page_bytes=getattr(r,'reused_page_bytes',0),recyclable_bytes=recycled,narrowed_textures=len(narrowed),recycled_bytes=getattr(b,'recycled',0),resource_bytes_added=r.added_bytes,compressed_bytes_added=len(b.raw),
            palette=result,tags=a.report+i.added,materials=a.materials.report,
            labels_added=len(labels),layouts=[str(p) for p in args.layout],
            validation='Serialized candidate only; native selection and gameplay not yet verified')
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_bytes(payload)
        args.report.write_text(json.dumps(report,indent=2))
        print(f'Built {args.output}: {len(payload):,} bytes; {len(labels)} new palette entries')
    finally:
        if a:a.close()
        b.close();mcc.close();source.close()


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('basis','bindings','reach','mcc','shared','disc','xex','bridge','output','report'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--layout',type=Path,action='append',required=True)
    parser.add_argument('--known-names',type=Path,help='palette manifest naming earlier staged (unnamed) pieces')
    parser.add_argument('--tag-names',type=Path,action='append',help='add_stock_tags.py report naming stock tags it added')
    parser.add_argument('--reuse-pages',action='store_true',help='point new resources at identical existing pages')
    parser.add_argument('--reserve',type=lambda v:int(v,0),default=0x400000)
    build(parser.parse_args())
