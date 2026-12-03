#!/usr/bin/env bash
# Sword Base: the ho2h3 conversion (Halo Online package, Isolation basis, tools\reach360-port\maps\swordbase.cfg) with the
# structure and placed-piece collision taken from the official Halo 3 tool's build of Bungie's HREK source (kit_donor.sh ->
# .local\swordbase\kit-out\<level>.map; tools\ho2h3\CollSwap.cs, private converter copy .local\swordbase\ho2h3-src with
# Penance's portal-plane fix and several donors allowed), then the lift glow texture, compaction, Forge item table order,
# DLC payload, Reach's own preview picture and the LIVE package. Same steps as Penance's tools\penance-port\build.sh.
# Usage: build.sh <package name>   -> .local\swordbase\candidate\<package name>
#   SWORDBASE_DONORS: HO2H3_COLLISION_DONOR value (default: the main BSP's donor; see swordbase-study.md)
set -euo pipefail
NAME=$1
cd /c/Programming/GitHub/OpenH3M
S=.local/swordbase; P=/c/Users/smmel/AppData/Local/Programs/Python/Python312/python.exe; T=tools/warlock-conversion/snapshot/tools
RP=.local/asset-tools/src/Assembly/src/ReachPort/bin/dev/ReachPort.exe
rm -rf $S/swap $S/payload $S/candidate $S/conv $S/pkg $S/payload.json $S/previews.json $S/package.json; mkdir -p $S/swap
export HO2H3_STOCK_DIR='C:\X360\ISOs\H3M\maps' HO2H3_DLL=/c/Programming/GitHub/OpenH3M/.local/swordbase/ho2h3-bin/ho2h3.dll HO2H3_EXCLUDE_STOCK=construct.map
export HO2H3_COLLISION_DONOR=${SWORDBASE_DONORS-'levels\multi\20_sword_slayer\20_sword_slayer|C:\Programming\GitHub\OpenH3M\.local\swordbase\kit-out\swordbase.map|C:\Programming\GitHub\OpenH3M\.local\swordbase\kit_collision_materials_swordbase.txt'}
M='C:\Programming\GitHub\OpenH3M\.local\swordbase\swap\swordbase.map'
# Reach glass as Halo 3 shaders (private converter; cfg glass_shader / param_alias lines, which the shared build_map.sh ignores)
CFG=tools/reach360-port/maps/swordbase.cfg
export HO2H3_GLASS_SHADER=$(grep -E '^glass_shader ' $CFG | head -1 | cut -d' ' -f2 | tr -d '\r')
export HO2H3_PARAM_ALIAS=$(grep -E '^param_alias ' $CFG | cut -d' ' -f2- | tr -d '\r' | paste -sd';')
bash tools/ho2h3/build_map.sh $CFG "$M" > $S/swap/build.out 2>&1
tail -1 $S/swap/build.out
# Lift glow light volume: Reach's "circular" albedo has no texture and no Halo 3 option; the converter left the stock
# grey default texture, which drew square slices. Stock Halo 3's own gravity lift light volume ("outer_glow", the same
# design: template _0_8_1, brightness ratio 2) uses fx\lens_flares\_bitmaps\light_volume_glow (in the Isolation basis).
# Lift light (2026-11-30): Reach's dynamic light (yellow 245/255/45, intensity range 0 -> 8 flickering at 10) blew the lift
# and its surroundings out to white in Halo 3; stock Halo 3's own gravity lift light runs 0.15 -> 0.5. Range scaled to 1/8
# (0 -> 1.0); colour and flicker unchanged. Chosen from pictures at 1/4, 1/8 and 1/16 (swordbase-study.md). ReachPort set
# cannot write function data: exact byte patch (refused unless the pattern occurs once); the set below re-seals checksums.
$P -I tools/swordbase-port/patch_bytes.py $S/swap/swordbase.map \
  03100000000000004100000000000000000000003A83126F3B03126F0000001408CDCDCD4120000000000000000000003F800000 \
  03100000000000003F80000000000000000000003A83126F3B03126F0000001408CDCDCD4120000000000000000000003F800000
"$RP" set "$M" 'ltvl:levels\multi\20_sword_slayer\fx\gravlift_oni_plasma|Light Volumes[0]/Render Method / Shader Properties[0]/Texture Constants[0]/Bitmap=bitm:fx\lens_flares\_bitmaps\light_volume_glow' | tail -1
# Atrium Covenant lift: Bungie's crate sword_cov_grav_lift converted with its own phantom (cfg convert / place lines);
# the stock grav lift is no longer touched (2026-11-30 v7 wrote Reach's values into it). Its light volume has the same
# untextured Reach "circular" albedo as the lift glow above (drew as a white block with square edges): same stock texture.
"$RP" set "$M" 'ltvl:objects\levels\multi\20_sword_slayer\sword_cov_grav_lift\fx\gravlift|Light Volumes[0]/Render Method / Shader Properties[0]/Texture Constants[0]/Bitmap=bitm:fx\lens_flares\_bitmaps\light_volume_glow' | tail -1
export TEMP='C:\Programming\GitHub\OpenH3M\.local\build-temp' TMP='C:\Programming\GitHub\OpenH3M\.local\build-temp'
$P -B $T/compact_native.py $S/swap/swordbase.map $S/swap/swordbase_compact.map --report $S/swap/compact.json > /dev/null
# compaction renumbers tags, which leaves the Forge item table out of the game's search order (Void's Forge crash)
$P -B $T/fix_simulation_order.py $S/swap/swordbase_compact.map $S/swap/swordbase_sorted.map | tail -1
mkdir -p $S/conv; mv $S/swap/swordbase_sorted.map $S/conv/isolation.map; rm $S/swap/swordbase_compact.map
$P -B $T/build_dlc_payload.py --converted $S/conv --stock .local/xenia-canary/game-local/maps --output $S/payload --report $S/payload.json --map sword_base > $S/payload.log 2>&1 || { tail -5 $S/payload.log; exit 1; }
# preview: Bungie's Sword Base picture from the Reach 360 game (maps\images\m_10_sword_slayer.blf; repack_preview.sh notes)
$P -B $T/build_dlc_previews.py --workshop D:/SteamLibrary/steamapps/workshop/content/976730 --payload $S/payload --report $S/previews.json --map sword_base --image sword_base=$S/preview/m_10_sword_slayer.jpg > $S/previews.log 2>&1 || { tail -5 $S/previews.log; exit 1; }
mkdir -p $S/pkg $S/candidate
$P -B $T/build_dlc_live.py --payload $S/payload --output $S/pkg/p.pending --report $S/package.json > $S/live.log 2>&1 || { tail -5 $S/live.log; exit 1; }
f=$(ls $S/pkg); mv $S/pkg/$f $S/candidate/$NAME; rmdir $S/pkg; rm -rf $S/conv $S/payload
echo "candidate $S/candidate/$NAME content id $f"
