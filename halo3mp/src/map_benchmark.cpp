// Developer-only, process-local spawn benchmark. Never writes map assets.
#include "developer_framerate.h"
#include <rex/cvar.h>
#include <rex/logging.h>
#include <rex/hook.h>
#include <rex/ui/presenter.h>
#include <rex/ppc/func.h>
#include <array>
#include <algorithm>
#include <bit>
#include <chrono>
#include <optional>
#include <mutex>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>
#include <windows.h>

REXCVAR_DEFINE_STRING(halo3mp_benchmark_map, "", "Halo3MP/Developer", "Expected internal map name for spawn benchmark");
REXCVAR_DEFINE_STRING(halo3mp_benchmark_variant, "", "Halo3MP/Developer", "Expected saved Forge layout name, if selected");
REXCVAR_DEFINE_STRING(halo3mp_benchmark_points, "", "Halo3MP/Developer", "Repository-local authored spawn coordinate list");
REXCVAR_DEFINE_UINT32(halo3mp_benchmark_seconds, 10, "Halo3MP/Developer", "Seconds measured at each spawn").range(5, 60);
REXCVAR_DEFINE_BOOL(halo3mp_benchmark_uncapped, false, "Halo3MP/Developer", "Release the frame cap when the benchmark starts placing the player (menus stay capped)");
REXCVAR_DEFINE_STRING(halo3mp_benchmark_track_box, "", "Halo3MP/Developer",
    "minx,miny,minz,maxx,maxy,maxz: after placement, log the camera every 250 ms and every object inside this box every 250 ms (read only, until exit)");
REXCVAR_DEFINE_BOOL(nohud, false, "Halo3MP/Developer",
    "Screenshots (with the spawn benchmark): hide the HUD and the first-person weapon. HUD: the engine's own chud_show "
    "flag held off. Weapon: at each capture the view moves onto the engine's flying camera at the same eye position and "
    "direction (as the script command camera_set_flying_cam_at_point does), then returns to the player's camera");
extern "C" void __imp__sub_8232E8B8(PPCContext&, uint8_t*);
// Halo 3 (Mythic) director_set_camera_mode(director, mode, transition seconds, force); called by the script commands
// camera_set_mode and camera_set_flying_cam_at_point (evaluators 0x822F23F8, 0x822F2488). Hooked below; the --nohud
// code calls the original through __imp__.
extern "C" void __imp__sub_82211DD8(PPCContext&, uint8_t*);

namespace {
using Clock = std::chrono::steady_clock;
std::atomic<bool> benchmark_input{false};
// Player placement runs on the game thread inside the simulation step (2026-12-12). The benchmark's frame code is
// called from the water renderer's throttle update (sub_8221E000 -> sub_82160F28, video_quality.cpp): mid-render.
// Calling the engine's object placement there crashed runs intermittently right after a placement (guest writes into
// code from the memory pool and elsewhere: Forge Gulch, Beaver Creek, Penance, Impacted with Relay; 4 of 112 logged
// runs, all within about a second of a placement). The request is queued here and carried out by
// RunPendingBenchmarkPlacement from the Forge per-player update (advanced_forge.cpp, sub_82281A98), where Advanced
// Forge calls the same routine. Outside Forge there is no such call: after kDirectAfter the old direct call is used.
struct PlacementRequest { uint32_t unit = 0; float x = 0, y = 0, z = 0, yaw = 0; };
std::mutex placement_mutex;
std::optional<PlacementRequest> placement_pending;
std::atomic<bool> placement_busy{false};
constexpr auto kDirectAfter = std::chrono::seconds(2);
void CallPlacement(PPCContext& ctx, uint8_t* base, const PlacementRequest& r) {
  PPCContext call = ctx;
  call.r1.u32 -= 0x200;
  const auto scratch = call.r1.u32 + 0x100;
  std::array<uint8_t, 36> saved{};
  std::memcpy(saved.data(), base + scratch, saved.size());
  const std::array<float, 9> pose{r.x, r.y, r.z + .1f, std::cos(r.yaw), std::sin(r.yaw), 0, 0, 0, 1};
  for (unsigned i = 0; i < pose.size(); ++i) {
    auto word = std::byteswap(std::bit_cast<uint32_t>(pose[i]));
    std::memcpy(base + scratch + i * 4, &word, 4);
  }
  call.r3.u32 = r.unit; call.r4.u32 = scratch; call.r5.u32 = scratch + 12;
  call.r6.u32 = scratch + 24; call.r7.u32 = 0; call.r8.u32 = 0;
  __imp__sub_8232E8B8(call, base);
  std::memcpy(base + scratch, saved.data(), saved.size());
}
std::atomic<int16_t> benchmark_right_x{0};
bool Read(uint8_t* base, uint32_t at, void* out, size_t size) {
  SIZE_T n = 0;
  return at >= 0x10000 && uint64_t(at) + size < 0xE0000000ull &&
      ReadProcessMemory(GetCurrentProcess(), base + at, out, size, &n) && n == size;
}
uint32_t Word(uint8_t* base, uint32_t at) {
  uint32_t value = 0;
  Read(base, at, &value, 4);
  return std::byteswap(value);
}
float Float(uint8_t* base, uint32_t at) { return std::bit_cast<float>(Word(base, at)); }
void Put(uint8_t* base, uint32_t at, float value) {
  auto word = std::byteswap(std::bit_cast<uint32_t>(value));
  std::memcpy(base + at, &word, 4);
}
uint32_t Object(uint8_t* base, uint32_t tls, uint32_t handle) {
  if (handle == 0xFFFFFFFFu) return 0;
  auto table = Word(base, tls + 0xA8);
  if ((handle & 65535) >= Word(base, table + 0x20)) return 0;
  auto header = Word(base, table + 0x44) + (handle & 65535) * 16;
  if ((Word(base, header) >> 16) != (handle >> 16)) return 0;
  return Word(base, header + 12);
}
// --nohud. Engine data used (read from the recompiled script command evaluators, see tools\headlong-port\README.md):
//  HUD: chud_show (0x822EEBC0) writes its boolean to byte 324 of the block at TLS+348, and every HUD element asks
//  0x8213F490(flags, element) "shown?" = flags[0] && flags[element]. The flag itself is restored every frame (two
//  game-state copies), so --nohud answers "no" in that routine instead.
//  Camera: directors at TLS+268, 352 bytes per local user; the director's camera object starts 4 bytes in. Camera
//  vtable entry 0 returns its mode, entry 20 sets the position, entry 24 sets the forward vector; mode 2 is the
//  flying camera. The director update 0x8213A698 puts a multiplayer player back in first person every frame unless
//  camera_control is on (byte at TLS+604), so while a --nohud capture holds the flying camera that update is skipped.
constexpr uint32_t kDirectors = 268, kCameraModeFlying = 2;
bool CallGuest(uint32_t address, PPCContext& call, uint8_t* base) {
  auto* fn = rex::runtime::ResolveIndirectFunction(address);
  if (!fn) return false;
  fn(call, base);
  return true;
}
std::atomic<bool> hold_camera{false};
// The game keeps two copies of its state and the frame hook alternates between them (different TLS block addresses),
// so the flying camera is applied, and later undone, in whichever copy the current frame uses until both agree.
struct FlyingView {
  bool want = false, have_view = false;
  uint32_t saved_mode = 3;
  std::array<float, 3> position{}, forward{};
  Clock::time_point release_until{};
  uint32_t Mode(PPCContext& ctx, uint8_t* base, uint32_t camera) {
    PPCContext call = ctx; call.r1.u32 -= 0x200; call.r3.u32 = camera;
    if (!CallGuest(Word(base, Word(base, camera)), call, base)) return 0xFFFFFFFFu;
    return call.r3.u32;
  }
  void SetMode(PPCContext& ctx, uint8_t* base, uint32_t director, uint32_t mode) {
    PPCContext call = ctx; call.r1.u32 -= 0x200;
    call.r3.u32 = director; call.r4.u32 = mode; call.f1.f64 = 0.0; call.r6.u32 = 0;
    __imp__sub_82211DD8(call, base);
  }
  bool Capture(uint8_t* base, uint32_t tls) {   // the player's current view: eye position and forward direction
    const auto observer = Word(base, tls + 0x2CC) + 0x110;
    for (unsigned i = 0; i < 3; ++i) { position[i] = Float(base, observer + i * 4); forward[i] = Float(base, observer + 0x28 + i * 4); }
    const float length = std::sqrt(forward[0]*forward[0] + forward[1]*forward[1] + forward[2]*forward[2]);
    if (!(length > .5f && length < 1.5f)) return false;
    for (auto& f : forward) f /= length;
    return have_view = true;
  }
  void Start(uint8_t* base, uint32_t tls) {
    if (!Capture(base, tls)) return;
    want = true; hold_camera.store(true);
    REXLOG_INFO("[nohud] flying camera at {},{},{} forward {},{},{}", position[0], position[1], position[2],
        forward[0], forward[1], forward[2]);
  }
  void Stop() {
    if (!want) return;
    want = false; hold_camera.store(false);
    release_until = Clock::now() + std::chrono::seconds(1);
  }
  void Tick(PPCContext& ctx, uint8_t* base, uint32_t tls) {
    const auto director = Word(base, tls + kDirectors);
    if (director < 0x10000) return;
    const auto camera = director + 4;
    const auto mode = Mode(ctx, base, camera);
    if (want && mode != kCameraModeFlying) {
      if (mode != 0xFFFFFFFFu) saved_mode = mode;
      SetMode(ctx, base, director, kCameraModeFlying);
      const auto table = Word(base, camera);
      PPCContext call = ctx; call.r1.u32 -= 0x200;
      const auto scratch = call.r1.u32 + 0x100;
      std::array<uint8_t, 16> saved{};
      std::memcpy(saved.data(), base + scratch, saved.size());
      for (unsigned i = 0; i < 3; ++i) Put(base, scratch + i * 4, position[i]);
      call.r3.u32 = camera; call.r4.u32 = scratch;
      CallGuest(Word(base, table + 20), call, base);
      for (unsigned i = 0; i < 3; ++i) Put(base, scratch + i * 4, forward[i]);
      call = ctx; call.r1.u32 -= 0x200; call.r3.u32 = camera; call.r4.u32 = scratch;
      CallGuest(Word(base, table + 24), call, base);
      std::memcpy(base + scratch, saved.data(), saved.size());
      REXLOG_INFO("[nohud] state copy at TLS {:#x}: camera mode {} -> flying", tls, mode);
    } else if (!want && mode == kCameraModeFlying && Clock::now() < release_until) {
      SetMode(ctx, base, director, saved_mode);
      REXLOG_INFO("[nohud] state copy at TLS {:#x}: camera mode {} restored", tls, saved_mode);
    }
  }
};
struct Benchmark {
  bool loaded = false, done = false;
  FlyingView flying;
  Clock::time_point flying_since{};
  std::string expected;
  std::vector<std::array<float, 4>> points;
  size_t index = 0;
  uint32_t players_offset = 0, handle = 0xFFFFFFFFu;
  int stage = 0;
  Clock::time_point since{}, sample_start{}, observed{};
  uint64_t first_frame = 0;
  bool position_valid = true;
  std::array<float, 3> camera{};
  // Place the player's unit at x,y,z facing yaw (the engine's own placement routine, as the benchmark always used),
  // queued for the game thread (see PlacementRequest).
  Clock::time_point queued_at{};
  void PlaceUnit(PPCContext&, uint8_t*, uint32_t unit, float x, float y, float z, float yaw) {
    std::lock_guard lock(placement_mutex);
    placement_pending = PlacementRequest{unit, x, y, z, yaw};
    placement_busy.store(true);
    queued_at = Clock::now();
  }
  // True while a queued placement has not been carried out yet; past kDirectAfter (no Forge tick) it is done here.
  bool PlacementWaiting(PPCContext& ctx, uint8_t* base) {
    if (!placement_busy.load()) return false;
    std::lock_guard lock(placement_mutex);
    if (!placement_pending) { placement_busy.store(false); return false; }
    if (Clock::now() - queued_at < kDirectAfter) return true;
    REXLOG_WARN("[map-benchmark] no Forge tick for {} s: placing from the frame hook (not in the simulation step)",
        std::chrono::duration_cast<std::chrono::seconds>(kDirectAfter).count());
    CallPlacement(ctx, base, *placement_pending);
    placement_pending.reset(); placement_busy.store(false);
    return false;
  }
  void Fail(const char* reason) {
    benchmark_input.store(false);
    REXLOG_ERROR("[map-benchmark] FAILED map={} point={} reason={}", expected, index + 1, reason);
    done = true;
  }
  void Frame(PPCContext& ctx, uint8_t* base) {
    if (done) return;
    if (!loaded) {
      expected = REXCVAR_GET(halo3mp_benchmark_map);
      const auto requested = REXCVAR_GET(halo3mp_benchmark_points);
      if (expected.empty() || requested.empty()) return;
      loaded = true;
      const auto path = std::filesystem::weakly_canonical(requested);
      const auto root = std::filesystem::weakly_canonical("C:/X360/ISOs/H3M/.local/OpenH3M-source/.local/map-benchmarks");
      auto rel = path.lexically_relative(root);
      if (rel.empty() || rel.is_absolute()) { Fail("points_outside_repository"); return; }
      for (const auto& part : rel) if (part == "..") { Fail("points_outside_repository"); return; }
      std::ifstream input(path);
      std::array<float, 4> point{};
      while (input >> point[0] >> point[1] >> point[2] >> point[3]) {
        for (auto v : point) if (!std::isfinite(v)) { Fail("nonfinite_spawn"); return; }
        points.push_back(point);
      }
      if (points.empty() || points.size() > 3) { Fail("invalid_spawn_count"); return; }
    }
    auto* presenter = open_h3m::developer::presenter.load();
    if (!presenter) return;
    const auto tls = Word(base, ctx.r13.u32);
    const auto game = Word(base, tls + 0x80);
    char path[261]{};
    if (!Read(base, game + 0x34, path, 260)) return;
    std::string actual(path);
    const auto slash = actual.find_last_of("/\\");
    const auto leaf = actual.substr(slash == std::string::npos ? 0 : slash + 1);
    if (leaf != expected) return;
    const auto expected_variant = REXCVAR_GET(halo3mp_benchmark_variant);
    if (!expected_variant.empty()) {
      const auto variant = Word(base, tls + 0x64) + 0x78;
      std::array<uint8_t, 32> name{};
      if (!Read(base, variant + 8, name.data(), name.size())) return;
      std::string actual_variant;
      for (unsigned i = 0; i < name.size() && (name[i] || name[i+1]); i += 2)
        actual_variant += name[i] ? '?' : char(name[i+1]);
      if (actual_variant != expected_variant) return;
    }
    if (!players_offset) {
      for (uint32_t offset = 0; offset < 0x800; offset += 4) {
        char label[8]{};
        if (Read(base, Word(base, tls + offset), label, sizeof(label)) &&
            std::memcmp(label, "players\0", 8) == 0) { players_offset = offset; break; }
      }
      if (!players_offset) return;
    }
    const auto players = Word(base, tls + players_offset);
    const auto unit = Word(base, Word(base, players + 0x44) + 0x28);
    const auto body = Object(base, tls, unit);
    if (!body) return;
    if (PlacementWaiting(ctx, base)) return;
    const auto now = Clock::now();
    if (REXCVAR_GET(nohud)) flying.Tick(ctx, base, tls);
    if (stage == 0) {
      if (REXCVAR_GET(halo3mp_benchmark_uncapped) && !open_h3m::developer::uncapped.load()) {
        // Menus need the cap for scripted input; release it only for the measurement itself.
        open_h3m::developer::uncapped.store(true);
        rex::cvar::SetFlagByName("host_guest_output_fps", "0");
        rex::cvar::SetFlagByName("d3d12_host_sync_interval", "0");
        rex::cvar::SetFlagByName("vsync", "false");
        REXLOG_INFO("[map-benchmark] frame cap released for measurement");
      }
      const auto& point = points[index];
      PlaceUnit(ctx, base, unit, point[0], point[1], point[2], point[3]);
      handle = unit; since = now; stage = 1; position_valid = true;
      benchmark_input.store(true);
      REXLOG_INFO("[map-benchmark] placed map={} actual={} point={} target={},{},{} handle={:#x}",
          expected, actual, index + 1, point[0], point[1], point[2], unit);
      if (!expected_variant.empty()) REXLOG_INFO("[map-benchmark] verified variant={}", expected_variant);
      return;
    }
    if (now - observed >= std::chrono::seconds(1)) {
      observed = now;
      const auto observer = Word(base, tls + 0x2CC) + 0x110;
      for (unsigned i = 0; i < 3; ++i) camera[i] = Float(base, observer + i * 4);
      const float dx = camera[0] - points[index][0], dy = camera[1] - points[index][1];
      const float dz = camera[2] - points[index][2];
      if (stage >= 3 && (unit != handle || !std::isfinite(dx + dy + dz) ||
          dx*dx + dy*dy > 2.25f || dz < -.5f || dz > 2.5f)) position_valid = false;
      REXLOG_INFO("[map-benchmark] view map={} point={} camera={},{},{} valid={}",
          expected, index + 1, camera[0], camera[1], camera[2], position_valid);
    }
    const auto observer_result = Word(base, tls + 0x2CC) + 0x110;
    const float actual_yaw = std::atan2(Float(base, observer_result + 0x2C), Float(base, observer_result + 0x28));
    const float yaw_error = std::remainder(points[index][3] - actual_yaw, 6.28318530718f);
    if (stage == 1) {
      if (!std::isfinite(yaw_error)) { Fail("invalid_camera_direction"); return; }
      const bool aligned = std::abs(yaw_error) < .04f;
      benchmark_right_x.store(aligned ? 0 : int16_t(-std::copysign(
          std::clamp(std::abs(yaw_error)*.65f, .4f, .7f), yaw_error)*32767));
      if (now - since > std::chrono::seconds(18) && !aligned) { Fail("camera_alignment_timeout"); return; }
      if (!aligned) return;
    }
    if (stage == 1 && now - since >= std::chrono::seconds(3)) {
      benchmark_right_x.store(0);
      if (REXCVAR_GET(nohud)) {
        if (!flying.want) {
          flying.Start(base, tls);
          if (!flying.want) { Fail("nohud_flying_camera"); return; }
          // the flying camera shows the player's own body: move it two units behind the camera, out of view
          const auto& point = points[index];
          PlaceUnit(ctx, base, unit, point[0] - 2.f * std::cos(point[3]), point[1] - 2.f * std::sin(point[3]), point[2], point[3]);
          flying_since = now;
          return;
        }
        if (now - flying_since < std::chrono::milliseconds(1500)) return;
      }
      REXLOG_INFO("[map-benchmark] aligned point={} target_yaw={} camera_yaw={}", index+1, points[index][3], actual_yaw);
      open_h3m::developer::capture_done.store(0);
      open_h3m::developer::capture_request.store(int(index + 1));
      stage = 2; since = now;
    } else if (stage == 2) {
      const int captured = open_h3m::developer::capture_done.load();
      if (captured < 0) { Fail("native_capture_failed"); return; }
      if (captured == int(index + 1)) { flying.Stop(); stage = 3; since = now; }
      else if (now - since > std::chrono::seconds(10)) Fail("native_capture_timeout");
    } else if (stage == 3 && now - since >= std::chrono::seconds(2)) {
      first_frame = presenter->guest_output_frame_count(); sample_start = now; stage = 4;
    } else if (stage == 4 && now - sample_start >= std::chrono::seconds(REXCVAR_GET(halo3mp_benchmark_seconds))) {
      const auto frames = presenter->guest_output_frame_count() - first_frame;
      const double seconds = std::chrono::duration<double>(now - sample_start).count();
      REXLOG_INFO("[map-benchmark] RESULT map={} point={} frames={} seconds={:.6f} fps={:.3f} valid={} camera={},{},{}",
          expected, index + 1, frames, seconds, frames / seconds, position_valid,
          camera[0], camera[1], camera[2]);
      if (++index == points.size()) {
        benchmark_input.store(false);
        done = true; REXLOG_INFO("[map-benchmark] COMPLETE map={} points={}", expected, points.size());
      } else stage = 0;
    }
  }
};
}
void ApplyMapBenchmarkInput(PPCContext& ctx, uint8_t* base, uint32_t user, uint32_t destination) {
  if (!benchmark_input.load() || user != 0 || ctx.r3.u32 != 0 || destination < 0x10000 || destination > 0xDFFFFFE0) return;
  static std::atomic<uint32_t> packets{0};
  const auto packet = std::byteswap(++packets);
  std::memcpy(base + destination, &packet, 4);
  std::memset(base + destination + 4, 0, 12);
  const auto right_x = std::byteswap(uint16_t(benchmark_right_x.load()));
  std::memcpy(base + destination + 12, &right_x, 2);
}
namespace {
// Read-only movement trace for map tests (conveyors, lifts): never writes guest memory.
struct Tracker {
  bool parsed = false, active = false;
  std::array<float, 6> box{};
  int position_offset = -1;
  Clock::time_point camera_at{}, objects_at{}, start{};
  void Frame(PPCContext& ctx, uint8_t* base, uint32_t players_offset, uint32_t handle) {
    if (!parsed) {
      parsed = true;
      const auto text = REXCVAR_GET(halo3mp_benchmark_track_box);
      if (text.empty()) return;
      if (std::sscanf(text.c_str(), "%f,%f,%f,%f,%f,%f", &box[0], &box[1], &box[2], &box[3], &box[4], &box[5]) == 6)
        active = true;
      else REXLOG_ERROR("[map-track] invalid box '{}'", text);
    }
    if (!active || !players_offset || handle == 0xFFFFFFFFu) return;
    const auto tls = Word(base, ctx.r13.u32);
    const auto now = Clock::now();
    if (start == Clock::time_point{}) start = now;
    const auto ms = std::chrono::duration_cast<std::chrono::milliseconds>(now - start).count();
    const auto players = Word(base, tls + players_offset);
    const auto unit = Word(base, Word(base, players + 0x44) + 0x28);
    const auto body = Object(base, tls, unit);
    const auto observer = Word(base, tls + 0x2CC) + 0x110;
    const float cx = Float(base, observer), cy = Float(base, observer + 4), cz = Float(base, observer + 8);
    if (body && position_offset < 0) {
      // Find the object position field from the player's body: the float triple under the camera.
      for (int o = 4; o + 12 <= 0x200; o += 4) {
        const float x = Float(base, body + o), y = Float(base, body + o + 4), z = Float(base, body + o + 8);
        if (std::abs(x - cx) < .05f && std::abs(y - cy) < .05f && cz - z > .2f && cz - z < 1.f) {
          position_offset = o;
          REXLOG_INFO("[map-track] object position offset {:#x}", o);
          break;
        }
      }
    }
    if (now - camera_at >= std::chrono::milliseconds(250)) {
      camera_at = now;
      float bx = 0, by = 0, bz = 0;
      if (body && position_offset >= 0) {
        bx = Float(base, body + position_offset); by = Float(base, body + position_offset + 4);
        bz = Float(base, body + position_offset + 8);
      }
      REXLOG_INFO("[map-track] t={} player unit={:#x} body={},{},{} camera={},{},{}", ms, unit, bx, by, bz, cx, cy, cz);
    }
    if (position_offset < 0 || now - objects_at < std::chrono::milliseconds(250)) return;
    objects_at = now;
    const auto table = Word(base, tls + 0xA8);
    const auto count = std::min<uint32_t>(Word(base, table + 0x20), 4096);
    const auto headers = Word(base, table + 0x44);
    for (uint32_t i = 0; i < count; ++i) {
      const auto header = headers + i * 16;
      const auto salt = Word(base, header) >> 16;
      if (!salt) continue;
      const auto object = Word(base, header + 12);
      if (!object || object == body) continue;
      const float x = Float(base, object + position_offset), y = Float(base, object + position_offset + 4);
      const float z = Float(base, object + position_offset + 8);
      if (!(x >= box[0] && y >= box[1] && z >= box[2] && x <= box[3] && y <= box[4] && z <= box[5])) continue;
      REXLOG_INFO("[map-track] t={} object handle={:#x} definition={:#x} pos={},{},{}", ms, (salt << 16) | i,
          Word(base, object), x, y, z);
    }
  }
};
}
// Called at the start of Halo 3's Forge per-player update (game thread, simulation step); carries out a queued
// benchmark placement. No guest write of its own besides the engine call's argument block on the guest stack below
// the caller's stack pointer (saved and restored).
void RunPendingBenchmarkPlacement(PPCContext& ctx, uint8_t* base) {
  if (!placement_busy.load()) return;
  std::lock_guard lock(placement_mutex);
  if (!placement_pending) return;
  CallPlacement(ctx, base, *placement_pending);
  placement_pending.reset(); placement_busy.store(false);
}
void UpdateMapBenchmark(PPCContext& ctx, uint8_t* base) {
  static Benchmark benchmark;
  static Tracker tracker;
  benchmark.Frame(ctx, base);
  tracker.Frame(ctx, base, benchmark.players_offset, benchmark.handle);
}
// --nohud hooks (see the notes above FlyingView)
extern "C" void __imp__sub_8213F490(PPCContext&, uint8_t*);
extern "C" void __imp__sub_8213A698(PPCContext&, uint8_t*);
REX_HOOK_RAW(sub_8213F490) {
  if (REXCVAR_GET(nohud)) { ctx.r3.u64 = 0; return; }
  __imp__sub_8213F490(ctx, base);
}
REX_HOOK_RAW(sub_8213A698) {
  if (hold_camera.load()) return;
  __imp__sub_8213A698(ctx, base);
}
// Other multiplayer camera code also calls director_set_camera_mode every frame: while a capture holds the flying
// camera, only a switch to flying (ours) is let through.
REX_HOOK_RAW(sub_82211DD8) {
  if (hold_camera.load() && ctx.r4.u32 != kCameraModeFlying) return;
  __imp__sub_82211DD8(ctx, base);
}
