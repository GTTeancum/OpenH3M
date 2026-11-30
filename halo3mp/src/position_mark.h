// Position marks: Ctrl+[ logs the map, the local player's position and the look direction (position_mark.cpp).
#pragma once
#include <string>
namespace spartan::position_mark {
void Request();              // window thread: the key combination was pressed
std::string TakeNotice();    // any thread: text of a mark logged since the last call, else empty
}
