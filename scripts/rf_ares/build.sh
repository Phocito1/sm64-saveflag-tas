#!/usr/bin/env bash
# Builds external/n64headless_rf/libn64.dll: the same headless core without pictures, with the timing knobs (S-12).
# Run: external/msys/msys64/usr/bin/bash.exe -l /c/data/N64/scripts/rf_ares/build.sh
set -euo pipefail
export PATH=/ucrt64/bin:/usr/bin:$PATH
ROOT=C:/data/N64
cmake -G Ninja -S $ROOT/scripts/rf_ares -B $ROOT/external/n64headless_rf \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++
cmake --build $ROOT/external/n64headless_rf -j 6
ls -la /c/data/N64/external/n64headless_rf/*.dll