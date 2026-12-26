#!/usr/bin/env bash
# S-17: external/n64headless_cs (no pictures) and external/n64headless_cs_vk (real pictures), both from external/cs_src, a copy of external/cm_src of S-16 (2026-12-26 10:41), plus a getter for the sound clock remainder.
# Run: external/msys/msys64/usr/bin/bash.exe -l /c/data/N64/scripts/cs_ares/build.sh
set -euo pipefail
export PATH=/ucrt64/bin:/usr/bin:$PATH
ROOT=C:/data/N64
for k in plain:n64headless_cs draw:n64headless_cs_vk; do
  cmake -G Ninja -S $ROOT/scripts/cs_ares/${k%%:*} -B $ROOT/external/${k##*:} -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++
  cmake --build $ROOT/external/${k##*:} -j 6
done
ls -la /c/data/N64/external/n64headless_cs/*.dll /c/data/N64/external/n64headless_cs_vk/*.dll