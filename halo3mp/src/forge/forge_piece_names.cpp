#include "forge_piece_names.h"
#include <rex/filesystem/devices/stfs_container_device.h>
#include <rex/filesystem/entry.h>
#include <rex/filesystem/file.h>
#include <rex/logging.h>
#include <rex/runtime.h>
#include <algorithm>
#include <array>
#include <bit>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <functional>
#include <optional>
#include <span>
#include <stdexcept>
#include <vector>

namespace forge {
namespace {
using Names = std::unordered_map<uint32_t, PieceInfo>;
using Reader = std::function<bool(uint64_t offset, std::span<uint8_t> out)>;

uint32_t Big32(const uint8_t* p) { return uint32_t(p[0]) << 24 | uint32_t(p[1]) << 16 | uint32_t(p[2]) << 8 | p[3]; }

// Halo 3 string ids (retail Xbox 360 cache): the namespace is bits 16-23; each has a first index in the string
// table. Namespace 0 below its minimum counts as the plain index.
uint32_t StringIndex(uint32_t id) {
  constexpr std::array<uint32_t, 9> kStart{0xC11, 0x4B7, 0xA7D, 0xB0F, 0xBAF, 0xB63, 0xBBF, 0xBF0, 0xC04};
  constexpr uint32_t kGlobalMinimum = 0x4B7;
  const uint32_t space = (id >> 16) & 0xFF, index = id & 0xFFFF;
  if (space >= kStart.size()) throw std::runtime_error("unknown string namespace");
  if (space == 0) return index < kGlobalMinimum ? index : index - kGlobalMinimum + kStart[0];
  return index + kStart[space];
}

// Halo 3 cache file: tag table -> scenario -> the three Forge palette blocks that hold scenery (Scenery,
// Teleporters, Goals; some maps spread their pieces over all three).
Names ReadCache(const Reader& read) {
  auto bytes = [&](uint64_t at, size_t size) {
    std::vector<uint8_t> out(size);
    if (!read(at, out)) throw std::runtime_error("read outside the map file");
    return out;
  };
  const auto header = bytes(0, 0x490);
  const auto h = [&](uint32_t at) { return Big32(header.data() + at); };
  if (h(0) != 0x68656164u) throw std::runtime_error("not a map file");  // "head"
  const uint32_t base = h(0x2E8), start = h(0x48C) + h(0x474);
  const auto offset = [&](uint32_t address) { return uint64_t(uint32_t(address - base + start)); };
  const auto index = bytes(offset(h(0x10)), 16);
  const uint32_t groups = Big32(&index[0]), tags = Big32(&index[8]);
  if (groups > 1024 || tags > 65535) throw std::runtime_error("unreasonable tag table");
  const auto group = bytes(offset(Big32(&index[4])), groups * 16);
  const auto tag = bytes(offset(Big32(&index[12])), tags * 8);
  std::optional<uint32_t> scenario;
  for (uint32_t i = 0; i < tags && !scenario; ++i) {
    const uint32_t g = uint32_t(tag[i * 8]) << 8 | tag[i * 8 + 1];
    if (g < groups && Big32(&group[g * 16]) == 0x73636E72u) scenario = Big32(&tag[i * 8 + 4]);  // "scnr"
  }
  if (!scenario) throw std::runtime_error("no scenario");

  const uint32_t count = h(0x158), textSize = h(0x15C), mask = h(0x46C);
  const uint32_t table = h(0x160) + mask, text = h(0x164) + mask;
  const auto name = [&](uint32_t id) {
    const uint32_t i = StringIndex(id);
    if (i >= count) throw std::runtime_error("string outside the table");
    const uint32_t at = Big32(bytes(uint64_t(table) + i * 4ull, 4).data());
    if (at >= textSize) throw std::runtime_error("string outside the text");
    const auto raw = bytes(uint64_t(text) + at, std::min<uint32_t>(128, textSize - at));
    std::string s;
    for (const auto c : raw) {
      if (!c) return s;
      s.push_back(char(c));
    }
    throw std::runtime_error("string too long");
  };

  const auto tagOffset = [&](uint32_t datum) -> std::optional<uint64_t> {
    const uint32_t i = datum & 0xFFFF;
    if (datum == 0xFFFFFFFFu || i >= tags) return std::nullopt;
    const uint32_t address = Big32(&tag[i * 8 + 4]);
    return address ? std::optional<uint64_t>(offset(address)) : std::nullopt;
  };
  // The first reference of a tag group within a definition's first bytes.
  const auto reference = [&](uint64_t at, uint32_t wanted, size_t span) -> std::optional<uint64_t> {
    const auto b = bytes(at, span + 16);
    for (size_t o = 0; o < span; o += 4)
      if (Big32(&b[o]) == wanted) return tagOffset(Big32(&b[o + 12]));
    return std::nullopt;
  };
  // Object -> model -> render model -> its first geometry compression bounds.
  const auto bounds = [&](uint32_t datum) -> std::optional<std::array<float, 6>> {
    const auto object = tagOffset(datum);
    const auto model = object ? reference(*object, 0x686C6D74u, 0x100) : std::nullopt;   // "hlmt"
    const auto render = model ? reference(*model, 0x6D6F6465u, 0x10) : std::nullopt;     // "mode"
    if (!render) return std::nullopt;
    const auto b = bytes(*render + 0x74, 8);
    if (!Big32(&b[0])) return std::nullopt;
    const auto raw = bytes(offset(Big32(&b[4])) + 4, 24);
    std::array<float, 6> v;
    for (size_t i = 0; i < 6; ++i) {
      v[i] = std::bit_cast<float>(Big32(&raw[i * 4]));
      if (!std::isfinite(v[i])) return std::nullopt;
    }
    return v;
  };

  Names result;
  for (const uint32_t block : {0x20Cu, 0x218u, 0x224u}) {
    const auto b = bytes(offset(*scenario + block), 8);
    const uint32_t n = Big32(&b[0]);
    if (!n) continue;
    if (n > 1024) throw std::runtime_error("unreasonable Forge palette");
    const auto rows = bytes(offset(Big32(&b[4])), n * 0x30);
    for (uint32_t k = 0; k < n; ++k) {
      const uint32_t datum = Big32(&rows[k * 0x30 + 12]), id = Big32(&rows[k * 0x30 + 16]);
      if (datum != 0xFFFFFFFFu && id) {
        PieceInfo piece{name(id), {}};
        try { piece.bounds = bounds(datum); } catch (const std::exception&) {}  // no size: no magnets for this piece
        result.emplace(datum, std::move(piece));
      }
    }
  }
  return result;
}

std::optional<Names> FromFile(const std::filesystem::path& path) {
  std::ifstream in(path, std::ios::binary);
  if (!in) return std::nullopt;
  return ReadCache([&](uint64_t at, std::span<uint8_t> out) {
    in.clear();
    in.seekg(std::streamoff(at));
    in.read(reinterpret_cast<char*>(out.data()), std::streamsize(out.size()));
    return size_t(in.gcount()) == out.size();
  });
}

std::optional<Names> FromPackage(const std::filesystem::path& path, const std::string& file) {
  using namespace rex::filesystem;
  if (!StfsContainerDevice::ReadPackageHeader(path)) return std::nullopt;
  StfsContainerDevice device("\\Device\\ForgePieceNames", path);
  if (!device.Initialize()) return std::nullopt;
  auto* entry = device.ResolvePath(file);
  if (!entry) return std::nullopt;
  File* opened = nullptr;
  if (entry->Open(FileAccess::kGenericRead, &opened) != 0 || !opened) return std::nullopt;
  struct Close { File* f; ~Close() { f->Destroy(); } } close{opened};
  return ReadCache([&](uint64_t at, std::span<uint8_t> out) {
    size_t got = 0;
    return opened->ReadSync(out, size_t(at), &got) == 0 && got == out.size();
  });
}
}  // namespace

Names ReadPieceNames(const std::string& scenario) {
  const auto* runtime = rex::Runtime::instance();
  if (!runtime || scenario.empty() || scenario.find_first_of("/\\:.") != std::string::npos) return {};
  const auto file = scenario + ".map";
  std::optional<Names> result;
  const auto merge = [&](const std::filesystem::path& from, std::optional<Names> found) {
    if (!found) return;
    REXLOG_INFO("Advanced Forge piece names: {} pieces of {} in {}", found->size(), scenario, from.string());
    if (!result) { result = std::move(found); return; }
    // The same map installed twice: which one the game loaded is not known here, so keep only what both agree on.
    REXLOG_WARN("Advanced Forge piece names: {} is installed more than once", scenario);
    std::erase_if(*result, [&](const auto& row) {
      const auto other = found->find(row.first);
      return other == found->end() || other->second != row.second;
    });
  };
  const auto attempt = [&](const std::filesystem::path& path, auto&& body) {
    try { merge(path, body()); }
    catch (const std::exception& e) { REXLOG_ERROR("Advanced Forge piece names: {}: {}", path.string(), e.what()); }
  };
  const auto stock = runtime->game_data_root() / "maps" / file;
  attempt(stock, [&] { return FromFile(stock); });
  std::error_code error;
  const auto packages = runtime->user_data_root() / "0000000000000000" / "4D5307E6" / "00000002";
  for (std::filesystem::directory_iterator it(packages, error), end; !error && it != end; it.increment(error)) {
    const auto path = it->path();
    std::error_code ignored;
    if (it->is_directory(ignored)) attempt(path / file, [&] { return FromFile(path / file); });
    else attempt(path, [&] { return FromPackage(path, file); });
  }
  return result ? std::move(*result) : Names{};
}
}  // namespace forge
