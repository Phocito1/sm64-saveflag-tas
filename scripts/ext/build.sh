#!/usr/bin/env bash
# Builds external/n64headless_ext/build/libn64.dll from our own source copy (external/n64headless_ext/src).
# Run: external/msys/msys64/usr/bin/bash.exe -l /c/data/N64/scripts/ext/build.sh
set -euo pipefail
export PATH=/ucrt64/bin:/usr/bin:$PATH
ROOT=C:/data/N64
cmake -G Ninja -S $ROOT/scripts/ext -B $ROOT/external/n64headless_ext/${OUT:-build} \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++
cmake --build $ROOT/external/n64headless_ext/${OUT:-build} -j 8