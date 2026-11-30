#!/usr/bin/env bash
# Penance shader corrections on the converted map (ReachPort set: bounds-checked field writes, then the integrity re-seal).
# Usage: fix_shaders.sh <windows path of the converted map>
#
# 1. Lichen and rock decals (ca_damnation_lichen, ca_damnation_decal_rock_01; 53 of their 89 placements are on the
#    waterfall wall). Their Reach template is not in the Halo Online package, so ho2h3 rebuilt the constants from a
#    guessed order and they land one slot off: bump_map 1,1,1,1 / u_tiles 0 / v_tiles 1,1,0,0. With u_tiles 0 every
#    pixel samples one column of the decal texture, drawn as dark polygon patches. Stock Halo 3 decals of the same
#    template (Valhalla's riverworld_granite_decal etc.) read bump_map 1,1,0,0 / u_tiles 1 / v_tiles 1; those values
#    are written here.
# 2. Wet cave rock (ca_damnation_main_chamber_wet, terrain): material 1's detail bump is ca_damnation_water_n, scrolled
#    down by one TranslationY function (period 3 s, routing -> texture transform 9), so water appears to run down the
#    rock. The waterfall is left out (user 2026-11-29), so the detail bump becomes the rock detail bump material 0 uses
#    and the scroll function's period goes from 3 s to 1e9 s (no visible movement). The routing entry stays: emptying
#    it crashed the map on load (v5: read of address 2 = entry 0's source index through the null block; the passes
#    still count that entry).
set -euo pipefail
M=$1
RP=/c/Programming/GitHub/OpenH3M/.local/asset-tools/src/Assembly/src/ReachPort/bin/dev/ReachPort.exe
A=()
for d in 'levels\dlc\cex_damnation\decals\ca_damnation_lichen' 'levels\dlc\cex_damnation\decals\ca_damnation_decal_rock_01'; do
  P="Decal[0]/Render Method / Shader Properties[0]/Real Constants"
  for v in "0 0 1.0" "0 1 1.0" "0 2 0.0" "0 3 0.0" "1 0 1.0" "1 1 1.0" "1 2 1.0" "1 3 1.0" "2 0 1.0" "2 1 1.0" "2 2 1.0" "2 3 1.0"; do
    set -- $v; A+=("decs:$d|$P[$1]/Values $2=$3")
  done
done
W='rmtr:levels\dlc\cex_damnation\shaders\ca_damnation_main_chamber_wet'
A+=("$W|Postprocess[0]/Textures[8]/Bitmap Reference=bitm:levels\dlc\cex_damnation\bitmaps\ca_damnation_rock_detail_n")
A+=("$W|Postprocess[0]/Overlays[0]/Time Period=1000000000.0")
# 3. Same shader, user 2026-11-29: basic rock, no wet layer. Material 1 (where the blend map puts the wet look) has the
#    same textures as material 0 but its own shine: environment (cubemap) contribution 50, tint blend 2, power 10.
#    Its nine lighting constants (20-28) are set to material 0's (11-19: specular 0.1, power 5, tint 1, fresnel 0.05,
#    area 0.001, analytical 0.5, environment 0, tint blend 0) and its detail bump scale (9) to material 0's 16, so both
#    layers draw as the same plain rock.
F="$W|Postprocess[0]/Float Constants"
c() { A+=("$F[$1]/Constant=$2 $2 $2" "$F[$1]/Constant w=$2"); }
c 20 1.0; c 21 0.1; c 22 5.0; c 23 1.0; c 24 0.05; c 25 0.001; c 26 0.5; c 27 0.0; c 28 0.0
A+=("$F[9]/Constant=16.0 16.0 0.0" "$F[9]/Constant w=0.0")
# 4. Overall brightness (user 2026-11-29: "the whole map is a bit darker overall"; per-map brightness fixes are authorized,
#    AGENTS.md). The map's camera settings are Reach's (exposure 1 stop, range -0.1..1.2, auto brightness -3) read by Halo
#    3's exposure code. Lifted by PENANCE_EXPOSURE_LIFT stops (default 0.6 = x1.5): exposure, its range and the auto
#    brightness target all move by the same amount, so the lift is not adapted away.
L=${PENANCE_EXPOSURE_LIFT:-0.6}
X='cfxs:levels\dlc\cex_damnation\post_fx\cex_damnation'
ev() { /c/Users/smmel/AppData/Local/Programs/Python/Python312/python.exe -c "print(f'{$1:.4f}')"; }
A+=("$X|Exposure / Strength=$(ev "1+$L")" "$X|Exposure / Exposure Range=$(ev "-0.1+$L") $(ev "1.2+$L")" "$X|Exposure / Auto Brightness=$(ev "-3+$L")")
$RP set "$M" "${A[@]}" | tail -1
