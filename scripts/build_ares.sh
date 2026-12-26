#!/usr/bin/env bash
# Builds external/n64headless/libn64.dll (headless ares core).
# Run: external/msys/msys64/usr/bin/bash.exe -l /c/data/N64/scripts/build_ares.sh
set -euo pipefail
export PATH=/ucrt64/bin:/usr/bin:$PATH
ROOT=C:/data/N64
python3 /c/data/N64/scripts/ares_headless/patch_ares.py
cmake -G Ninja -S $ROOT/scripts/ares_headless -B $ROOT/external/n64headless \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++
cmake --build $ROOT/external/n64headless -j 16
ls -la /c/data/N64/external/n64headless/*.dll
