#!/usr/bin/env bash
# Builds the changed ares v148 core (n64.dll) and the video writer (enc.exe) into emulator/build/.
# Windows only. Run it in an MSYS2 UCRT64 shell. Packages it needs:
#   pacman -S git patch mingw-w64-ucrt-x86_64-{clang,cmake,ninja}
set -euo pipefail
export PATH=/ucrt64/bin:/usr/bin:$PATH
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=$HERE/build
JOBS=${JOBS:-8}
mkdir -p "$OUT"
if [ ! -d "$OUT/ares" ]; then
  git -c core.autocrlf=false clone --depth 1 --branch v148 https://github.com/ares-emulator/ares "$OUT/ares"
fi
if [ ! -f "$OUT/ares/.patched" ]; then
  patch -d "$OUT/ares" -p1 --binary < "$HERE/ares-v148-console-sound.patch"
  touch "$OUT/ares/.patched"
fi
cmake -G Ninja -S "$HERE" -B "$OUT/obj" -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++
cmake --build "$OUT/obj" -j "$JOBS"
cp "$OUT/obj/libn64.dll" "$OUT/n64.dll"
clang++ -O3 -ffast-math -march=native -static -o "$OUT/enc.exe" "$HERE/../scripts/video/enc.cpp" \
  -lmfplat -lmfreadwrite -lmfuuid -lole32 -lgdiplus -lgdi32 -luser32
ls -la "$OUT/n64.dll" "$OUT/enc.exe"
