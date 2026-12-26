# Static analysis only (-fsyntax-only): nothing is built. __sgi gets past the compiler check in macros.h; NON_MATCHING and AVOID_UB stay off.
export PATH=/ucrt64/bin:/usr/bin:$PATH
cd /c/data/N64/external/sm64
for f in src/game/*.c src/engine/*.c src/menu/*.c src/audio/*.c src/goddard/*.c; do
 clang --target=mips-none-elf -mips2 -mabi=32 -fsyntax-only -O1 -Wno-everything -Wno-error -Wsometimes-uninitialized -Wuninitialized -Wconditional-uninitialized -Wreturn-type -Warray-bounds -ferror-limit=0 -fno-builtin -nostdinc -Iinclude -Iinclude/libc -Ibuild/us -Ibuild/us/include -Isrc -I. -D__sgi=1 -DVERSION_US=1 -DF3D_OLD=1 -D_LANGUAGE_C -DTARGET_N64 -D_FINALROM=1 $f 2>&1 | grep -E 'warning:|error:' 
done
