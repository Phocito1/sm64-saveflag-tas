#!/usr/bin/env bash
# Builds external/n64headless_cor/build/libn64.dll from our own source copy (external/n64headless_cor/src).
# Run: external/msys/msys64/usr/bin/bash.exe -l /c/data/N64/scripts/cor/build.sh
set -euo pipefail
export PATH=/ucrt64/bin:/usr/bin:$PATH
ROOT=C:/data/N64
python3 /c/data/N64/scripts/cor/patch_cor.py
cmake -G Ninja -S $ROOT/scripts/cor -B $ROOT/external/n64headless_cor/${OUT:-build} \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++
cmake --build $ROOT/external/n64headless_cor/${OUT:-build} -j 6