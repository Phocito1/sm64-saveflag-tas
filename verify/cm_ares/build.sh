#!/usr/bin/env bash
# Builds external/n64headless_cm/libn64.dll: the same headless core with paraLLEl-RDP drawing real pictures into RDRAM.
# Run: external/msys/msys64/usr/bin/bash.exe -l /c/data/N64/verify/cm_ares/build.sh
set -euo pipefail
export PATH=/ucrt64/bin:/usr/bin:$PATH
ROOT=C:/data/N64
cmake -G Ninja -S $ROOT/verify/cm_ares -B $ROOT/external/n64headless_cm \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++
cmake --build $ROOT/external/n64headless_cm -j 10
ls -la /c/data/N64/external/n64headless_cm/*.dll