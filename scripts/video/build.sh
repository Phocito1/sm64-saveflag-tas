#!/usr/bin/env bash
# Builds external/n64headless_av/libn64.dll (the real-picture core, plus a buffer that keeps the sound) and external/n64headless_av/enc.exe.
# The core source is untouched: only the host file is changed, in a generated copy.
# Run: external/msys/msys64/usr/bin/bash.exe -l /c/data/N64/scripts/video/build.sh
set -euo pipefail
export PATH=/ucrt64/bin:/usr/bin:$PATH
ROOT=C:/data/N64
SRC=$ROOT/external/n64headless_av_src/video
mkdir -p $SRC
sed -e 's#"${CMAKE_CURRENT_SOURCE_DIR}/../../external/ares-src"#"C:/data/N64/external/ares-src"#' \
    -e 's#"${CMAKE_CURRENT_SOURCE_DIR}/../ares_headless"#"C:/data/N64/scripts/ares_headless"#' \
    -e 's#^file(WRITE "${GEN}/host.cpp".*#include("C:/data/N64/scripts/video/host_audio.cmake")\n&#' \
    $ROOT/scripts/rsp_vulkan/CMakeLists.txt > $SRC/CMakeLists.txt
grep -q host_audio $SRC/CMakeLists.txt
cmake -G Ninja -S $SRC -B $ROOT/external/n64headless_av -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++
cmake --build $ROOT/external/n64headless_av -j 10
mkdir -p $ROOT/external/n64headless_hd
clang++ -O3 -ffast-math -march=native -static -o $ROOT/external/n64headless_hd/enc.exe $ROOT/scripts/video/enc.cpp -lmfplat -lmfreadwrite -lmfuuid -lole32 -lgdiplus -lgdi32 -luser32
clang++ -O2 -static -o $ROOT/external/n64headless_hd/small.exe $ROOT/scripts/video/small.cpp -lmfplat -lmfreadwrite -lmfuuid -lole32 -lpropsys -lshlwapi -luuid -luser32
clang++ -O2 -static -o $ROOT/external/n64headless_av/dec.exe $ROOT/scripts/video/dec.cpp -lmfplat -lmfreadwrite -lmfuuid -lole32 -lpropsys -lshlwapi -luuid -luser32
ls -la /c/data/N64/external/n64headless_av/dec.exe /c/data/N64/external/n64headless_av/*.dll /c/data/N64/external/n64headless_hd/enc.exe
