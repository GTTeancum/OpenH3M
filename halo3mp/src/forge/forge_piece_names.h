// Names of a map's Forge pieces, read from the map file the game loaded.
#pragma once
#include <array>
#include <cstdint>
#include <optional>
#include <string>
#include <unordered_map>

namespace forge {
struct PieceInfo {
  std::string name;
  std::optional<std::array<float, 6>> bounds;  // render model bounds x0 x1 y0 y1 z0 z1; none without a model
  bool operator==(const PieceInfo&) const = default;
};
// Object definition datum -> Forge palette name (e.g. "ff_bridge_2x3") and model size for the map whose scenario file is
// `scenario` ("void", "sandbox"). A definition's number changes whenever a map is rebuilt; its palette name does
// not, so the magnet tables are bound by name. Looks in the game's own maps folder and in every installed content
// package; reads files only, never game memory. Empty when the map file cannot be found or understood.
std::unordered_map<uint32_t, PieceInfo> ReadPieceNames(const std::string& scenario);
}  // namespace forge
