#!/usr/bin/env bash
# Builds external/n64headless_avcm/libn64.dll: the recorder core (scripts/video/build.sh) on the console sound model of S-16 (verify/cm_ares).
# Run: external/msys/msys64/usr/bin/bash.exe -l /c/data/N64/scripts/video/build_cm.sh
set -euo pipefail
export PATH=/ucrt64/bin:/usr/bin:$PATH
ROOT=C:/data/N64
SRC=$ROOT/external/n64headless_avcm_src
mkdir -p $SRC
sed -e 's#${CMAKE_CURRENT_SOURCE_DIR}#C:/data/N64/verify/cm_ares#g' \
    -e 's#^file(WRITE "${GEN}/host.cpp".*#include("C:/data/N64/scripts/video/host_audio.cmake")\n&#' \
    $ROOT/verify/cm_ares/CMakeLists.txt > $SRC/CMakeLists.txt
grep -q host_audio $SRC/CMakeLists.txt
cmake -G Ninja -S $SRC -B $ROOT/external/n64headless_avcm -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++
nice -n 10 cmake --build $ROOT/external/n64headless_avcm -j 8
ls -la /c/data/N64/external/n64headless_avcm/*.dll
