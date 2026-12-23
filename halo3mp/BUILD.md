# Halo 3 Multiplayer — ReXGlue static recompilation

Native x64 recompilation of the retail Halo 3: ODST Disc 2 (Multiplayer) XEX
using the [ReXGlue SDK](https://github.com/rexglue/rexglue-sdk).

## Status

2026-08-16 update: the Release build reaches the Halo 3 Mythic menus with the
3D menu background visible and can enter first-person Custom Games gameplay on
Last Resort/Zanzibar in a window. The repeatable Custom Games proof path uses a
recorded keyboard-controller route replayed as `input_script`, including the
pause before the final `A` press while the map/cache state settles. The
split-screen stress route is now a direct, screenshot-gated Custom Games path:
no menu clamping, no foreground keyboard input, and no foreground/window
capture. A clean manual route also reaches Forge gameplay on Zanzibar, and D-pad
Up toggles Forge build/monitor mode. Use the offline multiplayer surfaces for
testing; Xbox LIVE is intentionally out of scope, while split screen, system
link, Custom Games, Forge, and Theater are in scope.

Known current issues:

- The D3D12 host render-target path is the performance default. Halo 3 MP uses
  `render_target_path_d3d12=rtv`. Since 2026-11-30 it also uses
  `gamma_render_target_as_unorm16=true` (see "Gamma render targets" below);
  before that it used `false`, because the 16-bit form washed the 3D output to
  white. Accurate ROV remains available as a command-line override but is much
  slower on integrated GPUs.
- Generic memexport CPU readback is disabled for Halo 3 MP. The GPU writes are
  preserved, while avoiding synchronous GPU/CPU readback stalls. It can be
  restored for diagnostics with `--readback_memexport=true`.
- GPU logs still report memexport shader translation failures:
  `ShaderTranslator::GatherAluInstructionInformation: Couldn't extract memexport stream constant index`.
  These no longer block the menu background or the Zanzibar gameplay path.
- The prior Zanzibar-load fatal at guest `0x8263D938` is fixed by declaring that
  virtual-call thunk in `halo3mp_manifest.toml`.
- Four-player split-screen is the current validation target. The helper can now
  expose scripted synthetic input for users 0-3, including sticks and triggers,
  so it can stress movement and firing without requiring four physical
  controllers. `-SplitScreenStress` is the long-run stress target for real 2x2
  split-screen gameplay on Last Resort/Zanzibar.
- The original four-player cliff was caused by local-user/sign-in query churn,
  not viewport creation or scripted input. `halo3mp_132.log` measured 843856
  XamUser calls, dominated by 836596 sign-in-state queries, after user mask
  `0xf`; the local-user fast path removes that churn. Current valid four-player
  runs are GPU/backend limited near 29 FPS on a Radeon 780M rather than the old
  3-10 FPS range.
- Treat Theater Lobby runs as invalid for Custom Games/FPS proof. Validate smoke
  logs with `tools/analyze_smoke_log.ps1`, which requires a gameplay map load
  plus an autosave temp before FPS samples are accepted and now reports XamUser
  call summaries by FPS phase. Theater is in scope, but it is not a useful proof
  target until games can be recorded.

Windowed automated input helper:

```bash
.\run_windowed.ps1 -SmokeTest
```

`-SmokeTest` replays the recorded Custom Games/Zanzibar route and logs
host-measured guest-output FPS. By default it does not write captures. Add
`-Capture` only when a visual checkpoint is needed; the one-shot image is a PNG
written from the Rexglue presenter output, not from the foreground desktop or
window.

```bash
powershell -ExecutionPolicy Bypass -File .\tools\analyze_smoke_log.ps1
```

The analyzer reads the newest log by default and fails the run if it cannot
prove that the route reached gameplay. In particular, menu-only or Theater
Lobby runs must not be used as gameplay FPS evidence.

```bash
.\run_windowed.ps1 -OnePlayerStress
```

`-OnePlayerStress` starts the default Custom Games match on Last
Resort/Zanzibar, then drives user 0 with left-stick, right-stick, and
right-trigger input. It is log-only by default; add `-Capture` to write
`out/build/win-amd64-release/halo3mp_smoke_oneplayer_stress.png`.

```bash
.\run_windowed.ps1 -SplitScreenStress
```

`-SplitScreenStress` enables four offline local users with
`--xam_local_user_count=4`, enters the Custom Games lobby from the main menu,
starts the default Slayer match on Last Resort/Zanzibar, pulses virtual `START`
on users 1-3 after gameplay has loaded so they can join in progress, then drives
all four users with left-stick, right-stick, and right-trigger input. It is
log-only by default and emits one-second XamUser summaries for bottleneck
analysis.
Automated launches keep the game at Normal CPU priority and hide the game window.
The earlier request for Below Normal priority applied to the Codex app, not OpenH3M.
Add `-Capture` to write
`out/build/win-amd64-release/halo3mp_smoke_splitscreen_stress.png` from the
internal guest-output presenter. Use `-ExtraArgs` to append cvars for A/B
profiling runs, for example:

```bash
.\run_windowed.ps1 -SplitScreenStress -ExtraArgs '--occlusion_query_enable=false'
```

The detailed Halo job-system fiber trace is opt-in via
`--halo3mp_fiber_trace=true`. It is intentionally disabled by default because
the prior trace emitted over 11k `[fiber]` lines during one four-player capture
run and held the route at roughly 3-4 FPS during the bad window. The default
summary (`--halo3mp_fiber_summary_interval=1000`) keeps enough counters to
confirm that the override is active without flooding the log.

For a normal interactive windowed run:

```bash
.\run_windowed.ps1
```

Normal runs expose keyboard controls as user 0's controller and log transitions
so routes can be recreated:

- Arrow keys: D-pad
- WASD: left stick
- Enter/Space: A
- Esc/Backspace: B
- X/Y: X/Y
- P/O: Start/Back
- Q/E: LB/RB

The window title shows host-measured guest-output FPS, outside the in-game HUD.

For a bounded real-console System Link discovery probe:

```bash
.\run_windowed.ps1 -SystemLinkProbe
```

The probe uses synthetic controller input to open a fresh System Link Custom
Games host lobby, runs visibly for three minutes, and then exits. It writes only
bounded socket metadata to
`out/build/win-amd64-release/system_link_probe/system_link_probe.log`; packet
payloads are neither logged nor persisted. Add `-Capture` only for an internal
guest-output PNG checkpoint. The probe disables the keyboard-controller bridge
before launch, so its synthetic controls do not consume foreground keyboard
input. Add `-Headless` only when an explicitly hidden run is required.

Use `-SystemLinkProbeRole Find` to enter the System Link game browser instead.

`-RawSystemLink` opts into the Npcap-backed console transport. It opens the
selected Ethernet adapter non-promiscuously with a kernel BPF filter limited to
Xbox System Link IPv4 traffic from `0.0.0.1` on UDP port 3074. Packet payloads
are processed only in memory and never written to the log. The transport now
authenticates and decrypts retail Xbox XSP discovery broadcasts into Halo's UDP
sockets, and wraps Halo-generated discovery traffic with the title's XEX LAN
key for transmission to consoles. Only matching title IDs and exact Halo title
versions are delivered. Real-console discovery remains experimental until the
finder/host paths are validated end to end.

`-ReflectSystemLinkBeacon` is a diagnostic companion to `-RawSystemLink`. It
reflects one matching, authenticated, version-compatible beacon directly to
the console MAC that sent it. It does not forge authentication, broadcast the
frame to other devices, or persist its payload.

The `Find` probe path generates Halo's native broadcast discovery query and
records only bounded transport metadata; `Host` remains the default.

For an explicitly authorized console, append an address with
`-ExtraArgs '--xnet_system_link_probe_address=<console-ip>'` to duplicate that
same title-generated query to the console's UDP 3074 endpoint. This diagnostic
does not replace the authenticated raw transport required by retail consoles.

Run and validate a complete hidden, title-generated local discovery exchange
with:

```bash
.\tools\smoke_system_link_exchange.ps1
```

The smoke starts isolated host and finder instances, writes no captures, and
then runs `tools/analyze_system_link_exchange.ps1` over their bounded logs.

After the probe exits, summarize and validate its bounded diagnostics with:

```bash
.\tools\analyze_system_link_probe.ps1 -RequireConsoleDatagram
```

Exit code 2 means the OpenH3M host was ready but no console datagram reached its
owned UDP socket. The report lists only source address/port, packet counts, and
transport state.

Historical note from the earlier handoff follows.

Boots through the render path and runs the game's job scheduler. **Does not
reach the in-game menus.** It now stops cleanly and deterministically at a
guest-initiated bug check (below) — 154 log lines, 103 fiber switches, zero
access violations.

Working:

- Retail XEX decrypted (AES-128, `NORMAL`/`BASIC`) and analyzed — Title ID
  `4D5307E6`, base `0x82000000`, entry `0x82598C38`
- 5 guest modules recompiled and registered (~29.6k guest functions total)
- Cross-module guest DLL imports resolved — 161/161
- D3D12 device, shader translation, graphics pipelines, render targets
- Guest `MAIN_THREAD` / `RENDER` / `AUDIO` / `ASYNC_IO` / `NET_DEBUG` threads
- SDL audio submitting frames; XMP music started
- **Vblank interrupts delivered to the guest** (verified: 180+ callbacks)
- **Job-system fiber switching** — 103 cooperative switches, no faults

## Build / Run

```bash
cmake --preset win-amd64-release && cmake --build --preset win-amd64-release
```

```bash
halo3mp.exe --game_data_root=<extracted-disc> --gpu_plugin=xenos
```

`--gpu_plugin=xenos` is required. The Halo 3 MP app defaults D3D12 to the faster
`render_target_path_d3d12=rtv` path and disables 16-bit gamma render-target host
storage to preserve correct menu and world rendering. A validated four-player
Zanzibar stress run averaged 29.0 FPS over its 60-sample tail on a Radeon 780M,
with a 17.8 FPS transient minimum after all four users became active. The D3D12
plugin also caches identical index-buffer bindings within each command list. In
adjacent profiled four-player runs, the cache skipped 19.6% of indexed bindings
and improved the post-activation average from 26.70 to 28.38 FPS. A subsequent
profiler-off confirmation averaged 28.77 FPS with a 23.8 FPS minimum, valid
102-second and 130-second gameplay captures, and no fatal errors. Menus and the
pre-split-screen gameplay interval were near 30 FPS. This is not a locked 30 FPS
result, and brief loading or gameplay dips still occur.
An isolated-cache four-player A/B of DXBC switch-based control flow found no
runtime gain from disabling it: matched post-activation, pre-capture windows
averaged 23.08 FPS with the default and 23.01 FPS without switches. The default
remains enabled; the lower cold-cache figures are not representative of the
warmed 28.77 FPS result above.
Two later quality-neutral D3D12 experiments were also rejected. Specializing
pixel shaders for the active gamma render-target mask had the same 29.6 FPS
median as the legacy branch path and only a noisy 0.30 FPS advantage in a
matched stable window, while an earlier matched window was 0.94 FPS slower.
Disabling submission at primary-buffer boundaries removed mid-frame reopens,
but reduced four-player output to 15.8-20.8 FPS while frame-opening fence waits
rose to roughly 645 ms per second. The existing shader and submission behavior
is retained. With 3D engine utilization reaching 100%, low command-processor
CPU time, and no meaningful benefit from lower output resolution or anisotropy,
the remaining 1-3 FPS below the 30 FPS cap on the integrated Radeon 780M is a
hardware/backend ceiling rather than the former XamUser/sign-in bottleneck.
`game_data_root` must be a **directory** of extracted disc files
(`HostPathDevice` mounted as `game:` / `d:`). Rerun `tools/genstubs.py` after any
`rexglue codegen`.

## Fixes carried here

### 1. Cross-module guest imports (`tools/resolve_imports.py`)

ReXGlue v0.10 resolves `xboxkrnl`/`xam` imports but **not** guest DLL -> guest
DLL function imports; codegen declares those thunks with no bodies so the
modules will not link. `l360` imports 81 from `WavesLibDLL`, `q10` imports 80.

The export table is **not** the PE export directory — it is at the virtual
address in `security_info + 0x160` (`0x8A0A7CEC` for `WavesLibDLL`, inside
`.text`). The PE section headers are stale (`.edata` claims RVA `0xC0000`, past
the `0xB8000` image end). `xex2_export_table` is big-endian:
`imagebaseaddr@0x20, count@0x24, base@0x28, ordOffset[]@0x2C`, with
`addr = ordOffset[ord-base] + (imagebaseaddr << 16)`. Import records encode
`ordinal = value & 0xFFFF`, `type = value >> 24`, read from the decrypted
pre-patch image. 161/161 resolved.

### 2. Guest fiber switching (`src/fiber_switch.cpp`)

`sub_825B5FE0` is a one-instruction thunk `b 0x825B8320`. The blob at
`0x825B8320..0x825B8728` has no internal branches and is Halo 3's job-system
**fiber context switch**: save `r1`/`r14-r31`/`cr`/`lr`/`f14-f31`/VMX to the
TLS-held context, restore the same set from the incoming context in `r3`
(including `mtlr r7` at `0x825B8574`), install the new context pointer, load the
new stack pointer, tail-call `KeSetCurrentStackPointers` (ordinal `0x9B`).

On hardware the final return uses the *restored* `lr`. ReXGlue compiles `blr` to
`return`, so `ctx.lr` is inert: the host returned to the original C caller while
`ctx` held the incoming fiber's registers, leaving `r26` foreign and making
`stw r10,0(r26)` in `sub_822C50B0` write to guest address 0.

The override gives each guest context its own host fiber
(`ConvertThreadToFiber`/`CreateFiber`/`SwitchToFiber`). Suspended state is kept
host-side as a whole `PPCContext`; the guest-visible buffer is also written on
suspend and read on first resume.

| | log lines | access violations | fiber switches |
|---|---|---|---|
| before | 353 | 1 (null write) | n/a |
| after | 154 | **0** | 103 |

### 3. `maps/campaign.map`

The engine opens `d:\maps\campaign.map`; this MP-only disc ships the campaign
descriptor as `maps/info/halo3.campaign`. Copying it to `maps/campaign.map`
clears the failed open. (Kept — it removes a real error, though it did not move
the stopping point.)

### 4. Cache partitions (`src/system/runtime.cpp`)

The SDK deliberately registers no `cache0:`/`cache1:` device. Halo 3 probes
`cache000.map`..`cache014.map` on both. Real writable directories are now
mounted before the `NullDevice`. First-run opens still fail (the title *opens*
rather than creates them), so this did not move the stopping point either, but
the devices are correct to have.

## Current stop — guest bug check

```
[bugcheck] guest KeBugCheck path: r3=0x3 r4=0x1 r5=0x0 r6=0x704d7ed0 r7=0x0 lr=0x825a56a8
```

The worker fiber's job is dispatched by `sub_825B5FF0`:

```
lwz r11,256(r13)   ; KTHREAD
lwz r11,356(r11)   ; current fiber context
lwz r3,0(r11)      ; job argument  <- verified valid (0x827B3AE8)
mtctr r10 ; bctrl  ; job entry, from context r31 (0x8232C830 -> b 0x8232C6F8)
li r3,0 ; bl KeBugCheck   ; if the job ever returns
```

`sub_8232C6F8` is a **bit-stream decoder**: it seeds a 64-bit value from two
`0x8232A888` calls, sets a 32-bit count, then loops extracting 1 bit at a time
via `0x8232A9E8` (mask table at `0x8202AB40`, refill through `0x8232A7C8`),
yielding the fiber via `0x8232C590` each iteration. After 103 yields it panics
with code 3 through `0x825A55F8` -> `sub_825A49B0` -> `KeBugCheck` (ordinal
`0x52`, thunk `0x82723AC4`).

`KeBugCheckEx_entry` flushes `stdout` but not the file logger before
`debug::Break()`, so its `*** STOP` line never reaches the log — which is why
this presents as a bare `0x80000003` with an ntdll RIP. The hook at the bottom
of `src/fiber_switch.cpp` logs and flushes instead.

### Hypotheses tested and eliminated

- **Vblank starvation** — the guest interrupt callback `0x821A4F50` fires
  normally (180+ deliveries). Not it.
- **Bad job argument** — `r3` is a valid pointer; its zeroed fields are
  initialized by the decoder itself. Not it.
- **Wrong fiber context offsets** — `r31`/`r1`/`lr` load correctly
  (`r31=0x8232C830`, `sp=0x704D7FB0`). Not it.
- **Cross-thread fibers** — all 103 switches occur on one thread. Not it (but
  it is a latent bug: Windows fibers are thread-affine, and the vblank callback
  runs on the vsync thread).
- **Suppressing the bug check** — the title continues with broken invariants and
  dies in an access violation inside the fiber entry. Strictly worse; reverted.
- **Non-fatal kernel debug breaks** — produces thousands of retry-loop log lines
  and still dies. Reverted (`git checkout src/kernel/xboxkrnl/xboxkrnl_debug.cpp`).
- **`share_registers`**, **guest SEH**, **writing registers back to the guest
  context buffer** — no effect (see git history).

### Next step

Work out what the decoder is decoding. Its refill source is `0x8232A7C8`;
tracing where that buffer is filled should reveal which asset or stream is
malformed, and whether the producer is another job that never ran.

## Manual work required

Static analysis leaves branch targets outside any discovered function; each is
declared in `halo3mp_manifest.toml` **in the owning module's table**, or the
runtime rejects the mapping and aborts. 14 declared. Classify new ones with
`tools/classify.py`: a target preceded by a `bl` is mid-function and needs
`share_registers = true`.

## Debug build

Release has no PDB. Build with CodeView into a separate directory (links against
the Release SDK):

```bash
cmake -S . -B out/build/dbg -G Ninja -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_FLAGS="-march=x86-64-v3 -gcodeview -g" -DCMAKE_EXE_LINKER_FLAGS="-Xlinker /DEBUG:FULL" -DCMAKE_SHARED_LINKER_FLAGS="-Xlinker /DEBUG:FULL"
```

`src/main.cpp` installs a vectored handler writing `halo3mp_fault.txt` (RIP,
module base, RVA, enclosing guest function via `PPCImageConfig.func_mappings`,
and a backtrace with module names). Symbolize against preferred base
`0x140000000`:

```bash
llvm-symbolizer --obj=halo3mp.exe 0x140000000+<rva>
```

`src/system/xmemory.cpp` is patched to log guest `lr`, `last_indirect_target`,
`r1`, `r3` on an unhandled access violation.

## Helper scripts (`tools/`)

`xdvdfs.py` / `extract_all.py` (XDVDFS parse + extract, base `0xFD90000`),
`xexlib.py` (XEX2 header, AES, BASIC decompression), `resolve_imports.py`
(export table + import ordinals), `genstubs.py`, `classify.py`, `dis.py`
(PPC disassembly via the SDK's binutils), `findlongjmp.py`, `addfunc.py`,
`autofix.sh`.

## Host font texture invalidation fix

Apply `patches/rexglue-sdk-texture-upload-invalidation.patch` to the existing
rexglue SDK source root (check first with `git apply --check`). It preserves dirty
texture state when CPU writes invalidate source pages before texture watches are
registered. It changes no guest game code, maps or network protocol.

From the OpenH3M repository root, reuse the existing configured SDK build:

```powershell
$env:TEMP = (Resolve-Path work/build-temp).Path
$env:TMP = $env:TEMP
$env:PATH = 'C:\Program Files\LLVM\bin;' + (Resolve-Path work/rexglue-sdk/out/win-amd64).Path + ';' + $env:PATH
$hook = (Resolve-Path tools/warlock-conversion/snapshot/tools/font_upload_race.cmake).Path
cmake -S work/rexglue-sdk -B work/rexglue-sdk/out/pacing-release "-DCMAKE_PROJECT_INCLUDE:FILEPATH=$hook"
cmake --build work/rexglue-sdk/out/pacing-release --target font_upload_race rexgpu-xenos -j 2
& work/rexglue-sdk/out/pacing-release/font_upload_race.exe
```

The optional test target is excluded from normal builds. Exit 0 requires both
normal and deliberately interrupted uploads to refresh correctly and stable draws
to remain cached. The fake upload backend uses the real SDK cache and invalidation
code; it does not exercise D3D rendering. Complement with the recorded native
Forge palette route and inspect its native capture (see FORGE-WORLD.md).
Deploy only the rebuilt `out/win-amd64/rexgpu-xenos.dll` into the authorized shared
installation with the game closed. Keep one rollback inside the repository.
Old GPU-address-pinned draw probes must be remapped before using the new DLL.


### Halo 3 lens-flare occlusion snapshots

Apply `patches/rexglue-sdk-occlusion-query-snapshots.patch` after the existing SDK
patches. Halo 3 uses different BEGIN and END sample-count addresses; matching
those addresses disabled host occlusion and made vehicle flares show through
geometry. The fix uses the active query interval and a zero BEGIN baseline.
Build `rexgpu-xenos` in the existing `work/rexglue-sdk/out/pacing-release` tree;
only `out/win-amd64/rexgpu-xenos.dll` changes. The first zero and nonzero results
are logged for diagnosis. See `tools/warlock-conversion/FORGE-LIGHTING.md` for
native validation and the separate map-material correction.

### Heavy-map host performance (2026-10-26)

The shared SDK checkout contains the validated performance changes. Build with
`tools/video-options/build.ps1`; it rebuilds the runtime/GPU/game and runs the
settings and pacing checks. The deployed configuration enables
`d3d12_async_occlusion_readback=true`; generic SDK default remains false.

Preserved incremental deltas, in order on the established SDK baseline:

1. `patches/rexglue-sdk-heavy-map-pacing.patch`
2. `patches/rexglue-sdk-gpu-execution-timing.patch`
3. `patches/rexglue-sdk-async-occlusion-readback.patch`
4. `patches/rexglue-sdk-draw-stage-timing.patch` (optional diagnostic only)

Keep the earlier occlusion-query-snapshots and upload-coherency changes.
`rexglue-sdk-batch-occlusion-queries.patch` records a rejected experiment and
must not be applied. The older build_host_runtime.ps1 patch list is not a
complete reconstruction of the current SDK baseline; do not use it to replace
this working checkout. Clean-checkout reconstruction remains to be consolidated.
See `tools/video-options/PERFORMANCE-2026-10-26.md` for measured results and
repeatable process-local test commands. Diagnostics are off during normal play.


## Host input focus (2026-10-28)

Apply `patches/rexglue-sdk-input-focus.patch` after the existing SDK input patches.
Rebuild the runtime and app together with `tools/input-focus/build.ps1` from the
repository root. This also runs the process-local focus check. See
`tools/input-focus/README.md` for coverage and the in-game testing boundary.

## Native video quality and timing (2026-10-28)

Apply `patches/rexglue-sdk-video-quality-metrics.patch` after the existing
video-options and GPU-execution-timing patches. Rebuild the runtime, GPU plugin
and app together using `tools/video-options/build.ps1`. Native quality hooks
are in `src/video_quality.cpp`; their cvars and pure scaling math are separate
for the focused settings check. See `tools/video-options/QUALITY-IMPLEMENTATION.md`
for the combined in-game run, persistence fix and precise evidence limits.


### Small resolve feedback for native exposure (2026-10-29)

Powerhouse runtime probes confirmed that disabling CPU resolve readback leaves
native auto-exposure at zero stops. The application now defaults D3D12 to fast
(delayed) resolve readback with an 8192-byte maximum per surface. GPU resolves
still run for every surface; larger CPU copies are skipped. Explicit shared
or D3D12 legacy readback settings override the application defaults.

Apply `patches/rexglue-sdk-small-resolve-readback.patch` after the current SDK
patch baseline (use --ignore-space-change for mixed line endings). It adds
`d3d12_readback_resolve_max_bytes`, with SDK default0 meaning unrestricted,
and checks submission completion before publishing a delayed CPU copy.
A missing/in-flight prior slot uses synchronized readback instead of copying
unfinished GPU data. Existing explicit readback modes retain their meaning.

Build rexgpu-xenos and halo3mp in work/rexglue-sdk/out/pacing-release with
project-local TEMP/TMP, and never rebuild DLLs while the candidate is running.
The application default is in src/halo3mp_app.h. Evidence and current binary
hashes: work/powerhouse/readback-runtime/final-manifest.json. Installed runtime
and maps have not been promoted. This does not establish console/System Link
validation or a general performance acceptance result.


### Position marks (Ctrl+[) (user 2026-11-30)

Pressing Ctrl+[ in the game window writes one line with where the local player is and where they are
looking, so a spot reported by eye ("the wall flickers here") can be found again exactly. The line goes to
the game log as `[position-mark]` and, so it survives log rotation, to `position-marks.log` beside the
program (`C:\X360\OpenH3M\position-marks.log` for the installed game). The window title confirms each mark
for about five seconds.

    #2 2026-11-30 00:41:03 map=sandbox id=730 layout="Sandbox" eye=-3.064,-27.968,-18.617 look=-0.029,0.589,0.808 yaw=92.8 pitch=53.9 feet=-3.064,-27.968,-18.617

- `map` is the scenario's internal name, `id` the map id, `layout` the loaded map variant's name.
- `eye` is the camera position and `look` its forward direction (what is on screen); `yaw` is degrees
  counter-clockwise from +X, `pitch` degrees above level.
- `feet` is the player object's origin; in a vehicle or on a turret it is replaced by `body_centre`.
- The count restarts at #1 each time the program starts; the file is appended to, never cleared.

Code: `src/position_mark.cpp` (reads the game state on the game thread once per frame, read only) and
`Halo3mpApp::OnKeyDown` in `src/halo3mp_app.h` (the key). Unattended check:
`--halo3mp_position_mark_times_ms=112500,158000` takes marks at those times after launch (run
`.local/forge-tests/ab2-magnets`: both lines written). The key press itself was not exercised by the
hidden run (no keyboard input is sent to hidden runs).

## Gamma render targets: 16-bit form and the transfer fix (2026-11-30)

Symptom: bullet and explosion marks drew as pale straight-edged squares on PC (stock maps too: frag grenade
on Guardian, rifle into the ground on Valhalla; Reflection, Headlong). Cause: with
`gamma_render_target_as_unorm16=false` the albedo buffer (k_8_8_8_8_GAMMA) is stored as raw gamma bytes and
blended in gamma space, so a double-multiply decal's neutral 0.5 lands as 0.753 and lightens its whole quad
by 1.5x. The console blends gamma targets in linear space.

Why the 16-bit form had been switched off: the SDK's render-target transfer between k_8_8_8_8 (raw EDRAM
bytes) and k_8_8_8_8_GAMMA (linear in R16G16B16A16_UNORM) ran its two conversions the wrong way round, so
every raw-to-gamma copy brightened the picture again (washed to white).
`patches/rexglue-sdk-gamma-transfer-direction.patch` swaps them (one block in
`src/graphics/d3d12/render_target_cache.cpp`). `src/halo3mp_app.h` now defaults the option to true.

Checked by looking, PC only: the marks blend without squares on Valhalla and Reflection; the picture is
otherwise unchanged (Reflection same view: mean difference 2 of 255); single-player uncapped speed
unchanged on Reflection (46.0 FPS both ways, two spots). Not measured in split screen. Not tested on the
Xbox 360 (the console needs nothing; this is host rendering only).

Installed copy (`C:\X360\OpenH3M`): only `rexgpu-xenos.dll` was replaced, and `Spartan.bootstrap.toml`
beside Spartan.exe sets `gamma_render_target_as_unorm16 = true` (the installed Spartan.exe predates the
source default). Rollback: delete that file and restore
`C:\Programming\GitHub\OpenH3M\.local\port-fix\rollback\rexgpu-xenos.installed-20261127.dll`.

### Lost dark shades with the 16-bit form (2026-12-22)

Symptom: dark surfaces broke up into blotchy, near-black patches ("16-bit walls"), worse a few seconds after the view
stopped. Found on Turf's shadowed walls; same pattern measured in one stock Guardian view. Only with
`gamma_render_target_as_unorm16=true`.

Cause: converting the 16-bit linear target back to 8-bit gamma truncates (as the console does), but UNORM16 can hold a
shade slightly below its exact value, so the raw -> linear -> raw round trip lost one gamma step for half the dark
codes. The target is transferred again and again, so shades sank until they piled up on every 16th step.
`patches/rexglue-sdk-gamma-shade-loss.patch` (apply after the gamma-transfer-direction patch) adds one UNORM16 step
before the truncation, in the six conversions in `src/graphics/d3d12/render_target_cache.cpp`. The Vulkan path was not
changed.

Checked, PC only: Turf's spawn bulkhead, near-black share 33 % unrepaired, 0 % repaired, same whole-picture brightness
(one run each, evidence `.local/port-fix/shade-loss`). Reflection, rifle at the wall from three spawns: normal marks, no
squares; those walls show none with the option off either, so this does not prove the squares stay away. Rifle and grenade
on Reflection's floors: not run (user tests it). Installed game started once in place: menus, map list and Turf load, wall clean, 29.8 FPS at that spot. Uncapped speed not compared. Not used on the Xbox 360.

Installed 2026-12-22 on the user's go-ahead: only `C:\X360\OpenH3M\rexgpu-xenos.dll` was replaced (sha256 1a22ec64f717...;
it also carries the opt-in draw-skip diagnostic, off by default). Rollback:
`C:\Programming\GitHub\OpenH3M\.local\port-fix\rollback\rexgpu-xenos.installed-20261210.dll`. The 20261127 rollback file named
above no longer exists.

## Screenshots without HUD or weapon (`--nohud`, developer build)

`--nohud=true` together with the spawn benchmark (`--halo3mp_benchmark_map`, `--halo3mp_benchmark_points`; e.g.
`tools/map-review/speed-review/run_pc_port.py ... --benchmark-points <file> --extra-args=--nohud=true`) hides the HUD
for the whole run and takes each spawn capture from the engine's flying camera at the player's eye position and
direction, so the first-person weapon and the player's body are not in the picture. Engine routines and offsets used,
and how they were found: `tools/headlong-port/README.md`, section "PC port: --nohud".

## Map list capacity: 100 maps on the PC port (user 2026-12-04)

The original game has room for 50 multiplayer maps: the "multiplayer levels" data array is created with 50 entries,
and the Select Map list keeps 50 rows inline with its row count directly after them. The list builder has no capacity
check, so the 50th map's row overwrites the count. Found 2026-12-04 when Turf became the 26th add-on map (24 stock +
26 = 50): the menu collapsed to "Recent Maps, Rat's Nest, Warlock".

User decision: "Patch it for Spartan. double if you can. users only 360 will have to pick and choose". Spartan (PC)
now holds 100 maps. **The Xbox 360 keeps the original limit: 24 stock maps + at most 25 add-on maps**; console users
choose which add-on packages to install.

`src/map_list_capacity.cpp` is generated by `tools/map-list-capacity/generate_map_list_capacity.py` from the
recompiled code (`generated/default`). Regenerate it after every re-recompilation. The generator refuses to run if
the original routines no longer read as expected. What it changes, and why each enlarged block lives where it does,
is in the generator's header. In short:
- The levels array (100 x 864 bytes) and the Select Map list object (102 rows) come from the runtime's system heap,
  not from the game's own pools. The first try took the bigger levels array from the game's pool; that starved the
  next global array, and the game crashed at startup.
- The list builder, row getters and map-name lookup are copies of the game's routines. The only changes are the
  moved row count, a 100-entry id buffer in each routine's enlarged stack frame, and a refusal to add a row once the
  list is full.

Check, 2026-12-04, private test install (`.local/maplist`) with the user's 26 add-on packages: the full alphabetical
list shows (Epitaph ... Turf), Turf is selected from it, and it loads and plays; the same on the installed game
(`C:\X360\OpenH3M`, run `.local/maplist/run-installed`). Only 50 maps exist, so entries 51-100 have not
yet been exercised.

## Large Forge objects held from outside — removed (2026-12-12)

A PC-only change kept very large Forge pieces (Impact's asteroids, 150-290 units across) at a distance when grabbed, so
the camera did not end up inside them (forge_large_hold.cpp plus a range change in forge_core.cpp ClampHoldDistance).
It was never deployed. Removed the same day from both source trees: the user took the asteroids off the Forge menu
("Since we won't be using asteroids as forge any longer, those items can be closed and cleaned up"), and no other
piece needs it. Holding is stock Halo 3 / Advanced Forge again (test_forge_core.cpp "large piece: maximum wins").

## Spawn benchmark moves the player in the simulation step (developer build, 2026-12-12)

The spawn benchmark (`--halo3mp_benchmark_points`) used to move the player by calling the engine placement routine
(sub_8232E8B8) straight from its frame hook, which runs inside the water renderer's update, mid-frame. 4 of 112 logged
runs with moves crashed within a second of a move (four maps). `map_benchmark.cpp` now queues the move and
`advanced_forge.cpp`'s Forge per-player update hook (sub_82281A98, game thread, simulation step) carries it out via
`RunPendingBenchmarkPlacement`; outside Forge, where that hook does not run, the move falls back to the direct call
after 2 s and logs "no Forge tick for 2 s". Evidence: `tools/impact-port/README.md` (crash with Relay loaded).
