"""Map-side staging allocator. Virtual addresses are preserved for existing tags.
No filesystem writes until save(); original cache is opened read-only.
"""
import struct
from cache_reader import Cache
class MapBuilder:
 def __init__(self,path,reserve=0x200000):
  self.cache=Cache(path);self.original=self.cache.data[:];self.reserve=reserve
  assert reserve%0x10000==0
  self.base=self.cache.base-reserve;self.meta=bytearray(reserve)+bytearray(self.original[self.cache.start:self.cache.start+self.cache.u(0x490)])
  self.allocations=[]
  self.used=0;self.raw=bytearray();self.debug=bytearray();self.locale=bytearray();self.header_updates={}
 def append_locale(self,payload):
  self.locale.extend(bytes((-len(self.locale))%4096));at=len(self.locale);self.locale.extend(payload)
  return self.cache.u(0x494)+self.cache.u(0x498)+at
 def append_debug(self,payload,align=4):
  self.debug.extend(bytes((-len(self.debug))%align));at=len(self.debug);self.debug.extend(payload)
  return (self.cache.u(0x47c)+self.cache.u(0x480)+at)&0xffffffff
 def recycle(self,address,size):
  # opt-in (2026-12-11): metadata a caller has proven dead (an old copy of a table it rewrites) is reused by alloc
  # before the reserve; only whole regions inside the original tag section are accepted
  lo=self.cache.base;hi=lo+self.cache.u(0x490)
  if size<=0 or not lo<=address<address+size<=hi:return False
  if not hasattr(self,'free'):self.free=[]
  self.free.append([address,size])
  # neighbouring dead regions (allocations are 16-byte aligned, so gaps under 16 bytes are padding) become one
  self.free.sort();merged=[]
  for a,n in self.free:
   if merged and a<=merged[-1][0]+merged[-1][1]+15:merged[-1][1]=max(merged[-1][1],a+n-merged[-1][0])
   else:merged.append([a,n])
  self.free=merged;return True
 def alloc(self,payload,align=16):
  # best fit: the smallest dead region that holds the payload (small allocations must not split a table-sized one)
  fits=[r for r in getattr(self,'free',[]) if ((r[0]+align-1)&~(align-1))+len(payload)<=r[0]+r[1]]
  for region in sorted(fits,key=lambda r:r[1])[:1]:
   at=(region[0]+align-1)&~(align-1)
   if True:
    self.meta[at-self.base:at-self.base+len(payload)]=payload
    region[1]-=at+len(payload)-region[0];region[0]=at+len(payload)
    self.recycled=getattr(self,'recycled',0)+len(payload)
    if not hasattr(self,'allocations'):self.allocations=[]
    self.allocations.append((at,len(payload)))
    return at
  at=(self.used+align-1)&~(align-1)
  if at+len(payload)>self.reserve:raise ValueError(f'Metadata reserve exhausted: {at}+{len(payload)} > {self.reserve} bytes')
  self.meta[at:at+len(payload)]=payload;self.used=at+len(payload)
  if not hasattr(self,'allocations'):self.allocations=[]
  self.allocations.append((self.base+at,len(payload)))
  return self.base+at
 def put(self,address,fmt,*values):struct.pack_into('>'+fmt,self.meta,address-self.base,*values)
 def read(self,address,size):return bytes(self.meta[address-self.base:address-self.base+size])
 def append_raw(self,payload):
  pad=(-len(self.raw))%0x1000;self.raw.extend(bytes(pad));off=self.cache.u(0x488)+len(self.raw);self.raw.extend(payload);return off
 def finish(self,salt):
  self.raw.extend(bytes((-len(self.raw))%0x1000));growth=len(self.raw);c=self.cache;h=bytearray(self.original[:c.start]);tail=self.original[c.start+c.u(0x490):]
  if hasattr(self,'compacted_raw'):
   raw_start=(c.u(0x484)+c.u(0x470))&0xffffffff
   if raw_start+c.u(0x488)!=c.start:raise ValueError('Noncontiguous basis raw section')
   h=bytearray(self.original[:raw_start]);self.raw=self.compacted_raw;growth=len(self.raw)-c.u(0x488)
  self.debug.extend(bytes((-len(self.debug))%0x1000));debug_growth=len(self.debug)
  debug_end=((c.u(0x47c)+c.u(0x46c))&0xffffffff)+c.u(0x480)
  if debug_growth:
   if debug_end>((c.u(0x484)+c.u(0x470))&0xffffffff) or debug_end>c.start:raise ValueError('Unsupported overlapping debug section')
   h[debug_end:debug_end]=self.debug
  self.locale.extend(bytes((-len(self.locale))%4096))
  if self.locale and ((c.u(0x494)+c.u(0x478))&0xffffffff)+c.u(0x498)!=len(self.original):raise ValueError('Localization section is not final')
  out=h+self.raw+self.meta+tail+self.locale
  def put(o,v):struct.pack_into('>I',out,o,v)
  put(8,len(out));put(0x18,c.u(0x18)+self.reserve);put(0x2e8,self.base);put(0x2f0,self.base);put(0x2f4,c.u(0x2f4)+self.reserve)
  put(0x480,c.u(0x480)+debug_growth);put(0x470,c.u(0x470)+debug_growth)
  # Section address adjustments are signed 32-bit displacements serialized
  # as words. Both the tag and following localization section can move
  # backwards when unused basis resources are compacted away.
  put(0x488,c.u(0x488)+growth);put(0x474,(c.u(0x474)+growth+debug_growth)&0xffffffff);put(0x490,c.u(0x490)+self.reserve);put(0x478,(c.u(0x478)+growth+self.reserve+debug_growth)&0xffffffff)
  put(0x498,c.u(0x498)+len(self.locale))
  for at,value in self.header_updates.items():put(at,value)
  # Imported/repacked resources invalidate the basis cache's optimized page
  # records and zone masks. 82203C58 gates that alternate layout on byte142;
  # clearing it selects the authoritative play/zone tables we actually built.
  # Leaving it enabled can reconstruct obsolete offsets via 8222C818 even
  # though every page in play has a valid checksum. No executable patch.
  out[0x142]=0
  assert self.base+c.u(0x18)+self.reserve==0xbfc00000
  from cache_integrity import finalize_cache
  finalization=finalize_cache(out,salt)
  self.reference_count_report=finalization['reference_counts']
  self.integrity_report=finalization['integrity']
  return out
 def close(self):self.cache.close()
