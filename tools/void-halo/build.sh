#!/usr/bin/env bash
# Installation 08 (Void with the Halo campaign's warthog-run sky, user 2026-12-04). Usage: build.sh <package name> [run folder, default inst08]
#   1. donor level levels\test\voidhalo\voidhalo (donor.py: Impacted's scenario with the warthog run's sky_03, camera
#      effects, atmosphere and chocolate mountain), built by the official H3EK tool (PC cache)
#   2. converted by ho2h3 (donor.cfg) to a 360 map that keeps the tag names; the PC build is deleted afterwards
#   3. stock folder .local\void-halo\stock: hard links to the 360 multiplayer disc maps plus the donor (zz_voidhalo.map)
#   4. Void built as usual (.local\glass-port\void_build.sh, tools\reach360-port\maps\void.cfg) with that stock folder,
#      so void.cfg's four "object" lines copy the donor's sky tags in place of Void's own
# Output: the candidate package in .local\glass-port\inst08\candidate\<package name> (stage only after its checks pass)
set -euo pipefail
NAME=$1; RUN=${2:-inst08}; R=/c/Programming/GitHub/OpenH3M; P=/c/Users/smmel/AppData/Local/Programs/Python/Python312/python.exe; V=.local/void-halo
cd $R
$P tools/void-halo/donor.py > /dev/null
(cd .local/h3ek-source && TEMP='C:\Programming\GitHub\OpenH3M\.local\h3ek-source\temp' TMP='C:\Programming\GitHub\OpenH3M\.local\h3ek-source\temp' ./tool.exe build-cache-file 'levels\test\voidhalo\voidhalo' pc > ../void-halo/kit-build.log 2>&1) || { echo kit failed; tail -5 $V/kit-build.log; exit 1; }
mv .local/h3ek-source/maps/voidhalo.map $V/voidhalo_mcc.map
mkdir -p $V/donor
HO2H3_STOCK_DIR='C:\X360\ISOs\H3M\maps' HO2H3_EXCLUDE_STOCK=construct.map bash tools/ho2h3/build_map.sh tools/void-halo/donor.cfg "$(cygpath -w "$PWD/$V/donor/voidhalo.map")" | tail -1
rm -f $V/voidhalo_mcc.map
rm -rf $V/stock; mkdir -p $V/stock
for m in /c/X360/ISOs/H3M/maps/*.map; do ln "$m" $V/stock/$(basename $m); done
ln $V/donor/voidhalo.map $V/stock/zz_voidhalo.map
HO2H3_STOCK_DIR="$(cygpath -w "$PWD/$V/stock")" bash .local/glass-port/void_build.sh tools/reach360-port/maps/void.cfg "$RUN" "$NAME"
