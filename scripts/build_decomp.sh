#!/usr/bin/env bash
# Builds the matching US ROM from the decomp inside MSYS2 (no WSL).
# Run: external/msys/msys64/usr/bin/bash.exe -lc /c/data/N64/scripts/build_decomp.sh
set -euo pipefail
ROOT=/c/data/N64
SM64=$ROOT/external/sm64
export PATH=/usr/bin:$ROOT/external/mips64/bin:$PATH

# Use the prebuilt IDO 5.3 recompilation instead of compiling it.
mkdir -p "$SM64/tools/ido-static-recomp/build/out"
cp -u "$ROOT"/external/ido53/* "$SM64/tools/ido-static-recomp/build/out/"
sed -i 's/^all: all-except-recomp ido-static-recomp$/all: all-except-recomp/' "$SM64/tools/Makefile"

# armips needs GNU extensions with current GCC.
sed -i 's/-std=c++11 -fno-exceptions/-std=gnu++17 -fno-exceptions/' "$SM64/tools/Makefile"

# Windows ld names -l libraries with a backslash, which the linker script does not match.
sed -i 's#-lultra -lgoddard -lgcc#$(BUILD_DIR)/libultra.a $(BUILD_DIR)/libgoddard.a $(BUILD_DIR)/libgcc.a#' "$SM64/Makefile"

cd "$SM64"
# GNU Make 4.4 picks the wrong leveldata.elf rule unless the texture segments already exist.
TEX=$(sed -nE 's#^\$\(BUILD_DIR\)/bin/([a-z_0-9]+)\.elf: +SEGMENT_ADDRESS := 0x09.*#\1#p' Makefile.split)
make VERSION=us -j16 $(for t in $TEX; do echo build/us/bin/$t.elf; done)
# Objects first, then one make call per level so each sees the finished texture segments.
LEVELS=$(sed -nE 's/.*level_rules,([a-z0-9_]+),.*/\1/p' build/us/level_rules.mk; echo intro ending menu)
make VERSION=us -j16 $(for l in $LEVELS; do [ -f levels/$l/leveldata.c ] && echo build/us/levels/$l/leveldata.o; done)
for l in $LEVELS; do [ -f levels/$l/leveldata.c ] && echo build/us/levels/$l/leveldata.elf; done | sort -u | xargs -P 8 -n 1 make VERSION=us
make VERSION=us -j16 "$@"
sha1sum build/us/sm64.us.z64
