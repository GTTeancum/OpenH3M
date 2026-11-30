// Position marks (user 2026-11-30). Ctrl+[ writes one line with the map, the local player's position and the
// look direction, so a spot the user reports by eye can be found again from the log. The key is read on the
// window thread (halo3mp_app.h); the game state is read here, on the game thread, once per frame.
// Read only: never writes guest memory.
#include "position_mark.h"
#include <rex/cvar.h>
#include <rex/filesystem.h>
#include <rex/hook.h>
#include <rex/logging.h>
#include <algorithm>
#include <array>
#include <atomic>
#include <bit>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <ctime>
#include <fstream>
#include <mutex>
#include <string>
#include <vector>
#include <windows.h>

REXCVAR_DEFINE_STRING(halo3mp_position_mark_times_ms, "", "Halo3MP/Developer",
    "Diagnostic for unattended runs: take a position mark (as Ctrl+[ does) at these times after launch, comma separated");

namespace {
using Clock = std::chrono::steady_clock;
const Clock::time_point process_start = Clock::now();
std::atomic<uint32_t> requested{0};
std::mutex notice_mutex;
std::string notice;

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
bool Triple(uint8_t* base, uint32_t at, std::array<float, 3>& out) {
  for (unsigned i = 0; i < 3; ++i) {
    out[i] = Float(base, at + i * 4);
    if (!std::isfinite(out[i])) return false;
  }
  return true;
}
// Object record from a handle (object table at TLS+0xA8: 16-byte headers, salt in the first word's high half).
uint32_t Object(uint8_t* base, uint32_t tls, uint32_t handle) {
  if (handle == 0xFFFFFFFFu) return 0;
  const auto table = Word(base, tls + 0xA8);
  if (table < 0x10000 || (handle & 65535) >= Word(base, table + 0x20)) return 0;
  const auto header = Word(base, table + 0x44) + (handle & 65535) * 16;
  if ((Word(base, header) >> 16) != (handle >> 16)) return 0;
  return Word(base, header + 12);
}
std::string Vector(const std::array<float, 3>& v) {
  char text[96];
  std::snprintf(text, sizeof(text), "%.3f,%.3f,%.3f", v[0], v[1], v[2]);
  return text;
}
// Marks asked for by the diagnostic option (times after launch).
uint32_t ScheduledMarks() {
  static bool parsed = false;
  static std::vector<long long> times;
  static size_t next = 0;
  if (!parsed) {
    parsed = true;
    const auto text = REXCVAR_GET(halo3mp_position_mark_times_ms);
    for (size_t at = 0; at < text.size();) {
      const auto comma = text.find(',', at);
      const auto item = text.substr(at, comma == std::string::npos ? std::string::npos : comma - at);
      char* end = nullptr;
      const long long value = std::strtoll(item.c_str(), &end, 10);
      if (end != item.c_str() && value >= 0) times.push_back(value);
      if (comma == std::string::npos) break;
      at = comma + 1;
    }
  }
  const auto elapsed = std::chrono::duration_cast<std::chrono::milliseconds>(Clock::now() - process_start).count();
  uint32_t due = 0;
  while (next < times.size() && elapsed >= times[next]) { ++next; ++due; }
  return due;
}
}

namespace spartan::position_mark {
void Request() { requested.fetch_add(1, std::memory_order_relaxed); }
std::string TakeNotice() {
  std::lock_guard lock(notice_mutex);
  std::string text;
  text.swap(notice);
  return text;
}
}

void UpdatePositionMark(PPCContext& ctx, uint8_t* base) {
  static uint32_t taken = 0, sequence = 0;
  if (const auto due = ScheduledMarks()) requested.fetch_add(due, std::memory_order_relaxed);
  const auto want = requested.load(std::memory_order_relaxed);
  if (want == taken) return;
  taken = want;   // several presses within one frame make one mark
  const auto tls = Word(base, ctx.r13.u32);
  if (tls < 0x10000) return;

  // Map: the scenario path's last part (e.g. "sandbox"), the map id and the map variant's name.
  std::string map = "unknown";
  if (const auto game = Word(base, tls + 0x80); game >= 0x10000) {
    char path[261]{};
    if (Read(base, game + 0x34, path, 260)) {
      const std::string full(path);
      const auto slash = full.find_last_of("/\\");
      const auto leaf = full.substr(slash == std::string::npos ? 0 : slash + 1);
      if (!leaf.empty()) map = leaf;
    }
  }
  uint32_t map_id = 0;
  std::string variant;
  if (const auto engine = Word(base, tls + 0x64); engine >= 0x10000) {
    map_id = Word(base, engine + 0x178);
    std::array<uint8_t, 32> name{};
    if (Read(base, engine + 0x78 + 8, name.data(), name.size()))
      for (unsigned i = 0; i + 1 < name.size() && (name[i] || name[i + 1]); i += 2)
        variant += !name[i] && name[i + 1] >= 32 && name[i + 1] < 127 ? char(name[i + 1]) : '?';
  }

  // View: the first local observer's eye position and forward direction (what is on screen).
  std::array<float, 3> eye{}, look{};
  bool view = false;
  float yaw = 0, pitch = 0;
  if (const auto observers = Word(base, tls + 0x2CC); observers >= 0x10000) {
    const auto observer = observers + 0x110;
    view = Triple(base, observer, eye) && Triple(base, observer + 0x28, look);
    const float length = std::sqrt(look[0] * look[0] + look[1] * look[1] + look[2] * look[2]);
    view = view && length > .5f && length < 1.5f;
    if (view) {
      for (auto& f : look) f /= length;
      yaw = std::atan2(look[1], look[0]) * 57.29578f;
      pitch = std::asin(std::clamp(look[2], -1.f, 1.f)) * 57.29578f;
    }
  }

  // Body: the first local user's unit (player-control table at TLS+120), its origin when it stands on its own.
  std::array<float, 3> feet{};
  bool body = false, carried = false;
  if (const auto controls = Word(base, tls + 120); controls >= 0x10000) {
    const auto object = Object(base, tls, Word(base, controls + 16));
    if (object) {
      carried = Word(base, object + 0x10) != 0xFFFFFFFFu;            // in a vehicle or attached: origin is relative
      body = Triple(base, object + (carried ? 0x20 : 0x54), feet);   // origin, else the world bounding-sphere centre
    }
  }

  ++sequence;
  char stamp[32]{};
  {
    const std::time_t now = std::time(nullptr);
    std::tm local{};
    localtime_s(&local, &now);
    std::strftime(stamp, sizeof(stamp), "%Y-%m-%d %H:%M:%S", &local);
  }
  std::string line = "#" + std::to_string(sequence) + " " + stamp + " map=" + map + " id=" + std::to_string(map_id);
  if (!variant.empty()) line += " layout=\"" + variant + "\"";
  if (view) {
    char angles[64];
    std::snprintf(angles, sizeof(angles), " yaw=%.1f pitch=%.1f", yaw, pitch);
    line += " eye=" + Vector(eye) + " look=" + Vector(look) + angles;
  } else line += " eye=unavailable";
  if (body) line += std::string(carried ? " body_centre=" : " feet=") + Vector(feet);
  REXLOG_INFO("[position-mark] {}", line);

  // The same line in a small file of its own beside the program, so it survives log rotation.
  const auto file = rex::filesystem::GetExecutableFolder() / "position-marks.log";
  if (std::ofstream out(file, std::ios::app); out) out << line << "\n";
  else REXLOG_ERROR("[position-mark] could not write {}", file.string());

  char shown[160];
  if (view) std::snprintf(shown, sizeof(shown), "Position %u logged: %s %.1f, %.1f, %.1f", sequence, map.c_str(), eye[0], eye[1], eye[2]);
  else std::snprintf(shown, sizeof(shown), "Position %u logged: %s (no view)", sequence, map.c_str());
  std::lock_guard lock(notice_mutex);
  notice = shown;
}
