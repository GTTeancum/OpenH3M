#!/usr/bin/env bash
# Sword Base collision donor: H3EK cache build of levels\test\<level>\<level> (official tool, from Bungie's HREK source
# authoring) -> original 360 Halo 3 cache, the same conversion as Penance's and Reflection's donors
# (tools\penance-port\kit_donor.sh). Only its structure collision and placed-piece collision are used: ho2h3's CollSwap
# takes them into the ho2h3 Sword Base (HO2H3_COLLISION_DONOR).
# Usage: kit_donor.sh <level, e.g. swordbase>   -> .local\swordbase\kit-out\<level>.map
set -u
L=${1:-swordbase}
R=/c/Programming/GitHub/OpenH3M; P=/c/Users/smmel/AppData/Local/Programs/Python/Python312/python.exe
T=tools/warlock-conversion/snapshot/tools; O=.local/swordbase/kit-out
MW='D:/SteamLibrary/steamapps/common/Halo The Master Chief Collection/halo3'   # read only
cd $R
(cd .local/h3ek-source && TEMP='C:\Programming\GitHub\OpenH3M\.local\h3ek-source\temp' TMP='C:\Programming\GitHub\OpenH3M\.local\h3ek-source\temp' ./tool.exe build-cache-file "levels\\test\\$L\\$L" pc > ../swordbase/kit-build-$L.log 2>&1) || { echo kit failed; tail -5 .local/swordbase/kit-build-$L.log; exit 1; }
mkdir -p $O; rm -f $O/$L.map $O/$L.json $O/$L.log
export TEMP='C:\Programming\GitHub\OpenH3M\.local\build-temp' TMP='C:\Programming\GitHub\OpenH3M\.local\build-temp'
$P -B $T/build_scenario_checkpoint.py --project C:/Programming/GitHub/OpenH3M --disc-maps C:/X360/ISOs/H3M/maps --slot zanzibar --stock-materials --stock-forge-palette \
  --mcc-shared "$MW/maps/shared.map" --source C:/Programming/GitHub/OpenH3M/.local/h3ek-source/maps/$L.map \
  --basis C:/X360/ISOs/H3M/maps/zanzibar.map --xex C:/Programming/GitHub/OpenH3M/.local/xenia-canary/game-local/default.xex \
  --sound-bank "$MW/fmod/pc/sfx.fsb" --decoder C:/X360/ISOs/H3M/.local/tools/vgmstream-r2117/vgmstream-cli.exe \
  --output $O/$L.map --report $O/$L.json > $O/$L.log 2>&1 || { echo convert failed; grep -E "Error|error" $O/$L.log | tail -5; exit 1; }
rm -f .local/h3ek-source/maps/$L.map
echo "donor $O/$L.map"
