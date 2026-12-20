"""Generate halo3mp/src/map_list_capacity.cpp: the PC port (Spartan) lists up to 100 multiplayer maps instead of 50.

User 2026-12-04: "Patch it for Spartan. double if you can. users only 360 will have to pick and choose". PC only; the
Xbox 360 keeps the original limit (the game's own code, unchanged on the console).

The original game (addresses are the real ones, as in the recompiled code) holds every multiplayer map in a data array
created with room for 50 ("multiplayer levels", levels init 0x820B6BF8 -> data_new 0x821FC628, 50 x 864 bytes), and
the Select Map list (one object, vtable 0x820574E8, created in 0x824DFB28 with the UI allocator 0x8249C140, 32,488
bytes) keeps its rows inline: 50 rows of 620 bytes from +1484, then the row count at +32484, the object's last field.
The list builder 0x82505B50 adds one or two header rows and then one row per map id (0x821F5860 into a 50-entry stack
buffer), with no capacity check: a 50th map's row is written over the count (stock 24 + 26 add-on maps on 2026-12-04:
the menu collapsed to two maps). A name lookup over the map ids (0x822953C8) also uses a 50-entry stack buffer.

Changes (each a copy of the recompiled routine with only these differences; everything else as the game):
  data_new          "multiplayer levels" (checked by name, size and flags) gets 100 entries instead of 50. The array is
                    allocated from the runtime's system heap (pages the runtime reserves and hands out; the game never
                    allocates there) and initialised by the game's own data-array init (0x821FC7B0). Not from the
                    game's pool: that has a fixed budget, and the extra 43 KB starved the next global array (first try,
                    2026-12-04: the game crashed at startup reading a null array).
  data_dispose      the levels array is returned to the system heap; the game's dispose is told it has no allocator.
  UI alloc / free   the Select Map list object (identified by its call site and size) is kObjectSize bytes from the
                    system heap: room for kRows rows, then the row count at the new last field (kCount, zeroed).
                    Freed back to the system heap; every other UI block goes to the game's UI heap as before.
  0x82505B50        list builder: row count at kCount; map ids fetched up to kMaxMaps into a 100-entry buffer placed
                    in the routine's own enlarged stack frame (above every original slot, below the saved registers);
                    a row is added only while the count is below kRows (refused, not written, when full).
  0x82505D68/D70/DE0  row count, row text and row value read the count at kCount.
  0x822953C8        name lookup: map ids fetched up to kMaxMaps into a 100-entry buffer in its own enlarged frame.
Usage: generate_map_list_capacity.py <halo3mp source dir>"""
import re, sys
from pathlib import Path

SRC = Path(sys.argv[1]); GEN = SRC / 'generated' / 'default'
K_MAPS, K_ROWS = 100, 102
K_COUNT = 1484 + K_ROWS * 620
K_SIZE = K_COUNT + 4

def body(name):
    for f in sorted(GEN.glob('halo3mp_recomp.*.cpp')):
        t = f.read_text()
        m = re.search(r'^DEFINE_REX_FUNC\(' + name + r'\) \{\n.*?^\}\n', t, re.S | re.M)
        if m: return f.name.replace('recomp', 'funcs').replace('.cpp', '.h'), m.group(0)
    raise SystemExit('missing ' + name)

def must(text, old, new, count):
    n = text.count(old)
    if n != count: raise SystemExit(f'expected {count} x {old!r}, found {n}')
    return text.replace(old, new)

out, headers = [], set()
def add(name, edits, static_name):
    h, t = body(name); headers.add(h)
    t = t.replace(f'DEFINE_REX_FUNC({name}) {{', f'static void {static_name}(PPCContext& __restrict ctx, uint8_t* base) {{', 1)
    for old, new, count in edits: t = must(t, old, new, count)
    if re.search(r'^\s*[^/\s].*(32484|32488)', t, re.M): raise SystemExit(name + ': an old offset is left')
    out.append(t)

count_edits = lambda n: [('ctx.r31.u32 + 32484', 'ctx.r31.u32 + kCount', n)]
# list builder
add('sub_82505B50', count_edits(21) + [
    ('ea = -1232 + ctx.r1.u32;', 'ea = -(1232 + kFrameGrowth) + ctx.r1.u32;', 1),
    ('ctx.r1.s64 = ctx.r1.s64 + 1232;', 'ctx.r1.s64 = ctx.r1.s64 + (1232 + kFrameGrowth);', 1),
    ('\t// li r11,50\n\tctx.r11.s64 = 50;', '\t// li r11,50 (now kMaxMaps)\n\tctx.r11.s64 = kMaxMaps;', 1),
    ('\tctx.r3.s64 = ctx.r1.s64 + 96;', '\tctx.r3.s64 = ctx.r1.s64 + 1232;   // id buffer moved past the original frame', 1),
    ('\tctx.r28.s64 = ctx.r1.s64 + 96;', '\tctx.r28.s64 = ctx.r1.s64 + 1232;', 1),
    # bounds check before a map row is written (after both "is this map listed" tests)
    ('\tif (ctx.cr6.eq) goto loc_82505D30;\n\t// lwz r11,32484(r31)',
     '\tif (ctx.cr6.eq) goto loc_82505D30;\n\tif (REX_LOAD_U32(ctx.r31.u32 + kCount) >= kRows) goto loc_82505D30;   // full: refuse\n\t// lwz r11,32484(r31)', 1),
], 'BuildMapList')
add('sub_82505D70', [('ctx.r11.u32 + 32484', 'ctx.r11.u32 + kCount', 1)], 'MapListText')
add('sub_82505DE0', [('ctx.r11.u32 + 32484', 'ctx.r11.u32 + kCount', 1)], 'MapListValue')
add('sub_822953C8', [
    ('ea = -1856 + ctx.r1.u32;', 'ea = -(1856 + kFrameGrowth) + ctx.r1.u32;', 1),
    ('ctx.r1.s64 = ctx.r1.s64 + 1856;', 'ctx.r1.s64 = ctx.r1.s64 + (1856 + kFrameGrowth);', 2),
    ('\tctx.r11.s64 = 50;', '\tctx.r11.s64 = kMaxMaps;', 1),
    ('\tctx.r3.s64 = ctx.r1.s64 + 192;', '\tctx.r3.s64 = ctx.r1.s64 + 1856;   // id buffer moved past the original frame', 1),
    ('\tctx.r31.s64 = ctx.r1.s64 + 192;', '\tctx.r31.s64 = ctx.r1.s64 + 1856;', 1),
], 'FindMapByName')
# the original routines must still read exactly as when this was written
h, t = body('sub_82505D68'); assert 'REX_LOAD_U32(ctx.r3.u32 + 32484)' in t, t
h, t = body('sub_824DFB28'); assert 'ctx.r3.s64 = 32488;\n\t// bl 0x8249c140\n\tctx.lr = 0x824DFC34;' in t
h, t = body('sub_821FC628'); headers.add(h)   # declares sub_821FC7B0, which data_new calls
assert 'ctx.r11.s64 = ctx.r11.s64 + 21;' in t and 'sub_821FC7B0(ctx, base);' in t and 'ctx.r11.u64 | 4;' in t
h, t = body('sub_821FC750'); assert 'REX_LOAD_U32(ctx.r31.u32 + 48)' in t
h, t = body('sub_8249C140'); h, t = body('sub_8249C238'); assert 'sub_82297508(ctx, base);' in t
h, t = body('sub_82505B50'); assert '__savegprlr_25(ctx, base);' in t   # 64-byte save area
h, t = body('sub_822953C8'); assert '__savegprlr_23(ctx, base);' in t   # 80-byte save area (kSaveAreaBytes)

head = f'''// Generated by tools/map-list-capacity/generate_map_list_capacity.py - do not edit by hand.
// Spartan (PC) lists up to {K_MAPS} multiplayer maps instead of the original 50 (user 2026-12-04). See the generator
// for the routines involved and why. The Xbox 360 keeps the original limit.
{chr(10).join('#include "../generated/default/' + h + '"' for h in sorted(headers))}
#include <rex/hook.h>
#include <rex/logging.h>
#include <rex/system/kernel_state.h>
#include <rex/system/xmemory.h>
#include <algorithm>
#include <cstring>
#include <mutex>
#include <vector>

namespace {{
constexpr int32_t kMaxMaps = {K_MAPS};                 // map ids fetched per list (was 50)
constexpr uint32_t kRows = {K_ROWS};                   // Select Map rows: header rows + kMaxMaps (was 50)
constexpr uint32_t kCount = {K_COUNT};                 // row count, now after row kRows-1 (was 32484)
constexpr uint32_t kObjectSize = {K_SIZE};             // Select Map list object (was 32488)
constexpr int32_t kIdBufferBytes = kMaxMaps * 4;      // the enlarged map id buffer
// Each copied routine's frame grows by kFrameGrowth. The id buffer sits at the original frame size (just above every
// original slot); the registers saved by __savegprlr (at most 80 bytes here, r23-r31 + lr) sit at the top of the grown
// frame, so the buffer must end below them.
constexpr int32_t kFrameGrowth = 512;
constexpr int32_t kSaveAreaBytes = 80;
static_assert(kIdBufferBytes + kSaveAreaBytes <= kFrameGrowth && kFrameGrowth % 16 == 0);
static_assert(kCount == 1484 + kRows * 620 && kObjectSize == kCount + 4);
constexpr uint32_t kMultiplayerLevelsName = 0x8203D768;   // "multiplayer levels"
constexpr uint32_t kLevelSize = 864;                      // one multiplayer level entry
constexpr uint32_t kListAllocReturn = 0x824DFC34;         // return address of the list's allocation in 0x824DFB28
}}  // namespace

'''
tail = '''
extern "C" void __imp__sub_821FC628(PPCContext& __restrict, uint8_t*);
extern "C" void __imp__sub_821FC750(PPCContext& __restrict, uint8_t*);
extern "C" void __imp__sub_8249C140(PPCContext& __restrict, uint8_t*);
extern "C" void __imp__sub_8249C238(PPCContext& __restrict, uint8_t*);

// The two enlarged blocks come from the runtime's system heap (fresh pages the runtime reserves and hands out; the game
// never allocates there), not from the game's own pools: those have fixed budgets, and taking more from them starves a
// later allocation (2026-12-04: a 100-entry levels array left the next global array unallocated and the game crashed).
namespace {
std::mutex g_blocks_mutex;
uint32_t g_levels_block = 0;          // the "multiplayer levels" data array
std::vector<uint32_t> g_list_blocks;  // Select Map list objects currently alive

uint32_t SystemAlloc(uint32_t size) { return rex::system::kernel_memory()->SystemHeapAlloc(size, 0x20); }
void SystemFree(uint32_t address) { rex::system::kernel_memory()->SystemHeapFree(address); }
}  // namespace

// data_new(name, maximum, element size, flags, allocator) -> array. Same size formula and initialisation as the game's
// data_new (0x821FC628): (ceil(maximum/32) + 21) words of header and in-use bits, then maximum x element size.
REX_HOOK_RAW(sub_821FC628) {
  if (ctx.r3.u32 == kMultiplayerLevelsName && ctx.r4.u32 == 50 && ctx.r5.u32 == kLevelSize && ctx.r6.u32 == 0 &&
      std::memcmp(base + kMultiplayerLevelsName, "multiplayer levels", 19) == 0) {
    const uint32_t size = ((kMaxMaps + 31) / 32 + 21) * 4 + kMaxMaps * kLevelSize;
    const uint32_t block = SystemAlloc(size);
    if (block) {
      const uint32_t name = ctx.r3.u32, allocator = ctx.r7.u32;
      ctx.r3.u64 = block; ctx.r4.u64 = name; ctx.r5.u64 = kMaxMaps; ctx.r6.u64 = kLevelSize; ctx.r7.u64 = 0;
      ctx.r8.u64 = allocator;
      ctx.lr = 0x821FC6BC;
      sub_821FC7B0(ctx, base);   // the game's data array initialisation
      REX_STORE_U16(block + 42, REX_LOAD_U16(block + 42) | 4);
      { std::lock_guard<std::mutex> lock(g_blocks_mutex); g_levels_block = block; }
      ctx.r3.u64 = block;
      REXLOG_INFO("map list capacity: multiplayer levels {} entries at {:08X} ({} bytes, system heap)", kMaxMaps,
                  block, size);
      return;
    }
    REXLOG_ERROR("map list capacity: system heap refused {} bytes; multiplayer levels stays at 50", size);
  }
  __imp__sub_821FC628(ctx, base);
}

// data_dispose(array): the levels array goes back to the system heap, not to the game's pool allocator.
REX_HOOK_RAW(sub_821FC750) {
  uint32_t ours = 0;
  { std::lock_guard<std::mutex> lock(g_blocks_mutex);
    if (ctx.r3.u32 && ctx.r3.u32 == g_levels_block) { ours = g_levels_block; g_levels_block = 0; } }
  if (ours) REX_STORE_U32(ours + 48, 0);   // header's allocator: none, so the game's dispose frees nothing
  __imp__sub_821FC750(ctx, base);
  if (ours) SystemFree(ours);
}

// UI allocation: only the Select Map list object (its call site and its original size).
REX_HOOK_RAW(sub_8249C140) {
  if (ctx.lr == kListAllocReturn && ctx.r3.u32 == 32488) {
    const uint32_t block = SystemAlloc(kObjectSize);   // zeroed, so the row count at kCount starts at 0
    if (block) { std::lock_guard<std::mutex> lock(g_blocks_mutex); g_list_blocks.push_back(block); }
    else REXLOG_ERROR("map list capacity: system heap refused the {}-byte map list", kObjectSize);
    ctx.r3.u64 = block;   // 0 takes the game's own allocation-failure path
    return;
  }
  __imp__sub_8249C140(ctx, base);
}

// UI free
REX_HOOK_RAW(sub_8249C238) {
  bool ours = false;
  { std::lock_guard<std::mutex> lock(g_blocks_mutex);
    auto it = std::find(g_list_blocks.begin(), g_list_blocks.end(), ctx.r3.u32);
    if (ctx.r3.u32 && it != g_list_blocks.end()) { g_list_blocks.erase(it); ours = true; } }
  if (ours) { SystemFree(ctx.r3.u32); return; }
  __imp__sub_8249C238(ctx, base);
}

REX_HOOK_RAW(sub_82505B50) { BuildMapList(ctx, base); }
REX_HOOK_RAW(sub_82505D68) { ctx.r3.u64 = REX_LOAD_U32(ctx.r3.u32 + kCount); }
REX_HOOK_RAW(sub_82505D70) { MapListText(ctx, base); }
REX_HOOK_RAW(sub_82505DE0) { MapListValue(ctx, base); }
REX_HOOK_RAW(sub_822953C8) { FindMapByName(ctx, base); }
'''
dst = SRC / 'src' / 'map_list_capacity.cpp'
dst.write_text(head + '\n'.join(out) + tail, newline='\n')
print('wrote', dst, 'rows', K_ROWS, 'count at', K_COUNT, 'object', K_SIZE)
