# The changed ares, and how to replay the runs

The runs in this project only work in a version of the emulator **ares v148** that we changed to match sound timing measured on real consoles. This folder holds that change as one patch, a small player and a build script.

**You need:** Windows, a graphics driver with Vulkan, Python 3.9 or newer, [MSYS2](https://www.msys2.org/), and your own US copy of the game as a `.z64` file (SHA-1 `9bef1128717f958171a4afac3ed78ee2bb4e86ce`). No ROM is included and none can be asked for here.

## Build
In an MSYS2 **UCRT64** shell:

```
pacman -S git patch mingw-w64-ucrt-x86_64-{clang,cmake,ninja}
bash emulator/build.sh
```

The script downloads the official ares v148 source, applies `ares-v148-console-sound.patch`, and puts `n64.dll` and the video writer `enc.exe` into `emulator/build/`.

## Replay
```
python emulator/play.py <your ROM.z64> release/sm64-us-headset-the-end/sm64-us-headset-the-end.m64
python emulator/play.py <your ROM.z64> release/sm64-us-headset-door-skip/sm64-us-headset-door-skip.m64
```

It starts at power-on with an empty save, feeds in the controller input and prints when something happens. For the first file these lines should appear, among others:

```
frame    797  0:13.32  level 16 castle grounds
frame   4201  1:10.22  level 18 Vanish Cap Under the Moat
frame   5009  1:23.73  stage select byte is now F3
frame   5231  1:27.44  level 25 The End
```

| Option | What it does |
|---|---|
| `--video out.mp4` | also records a 1440x1080 video with sound and the controller |
| `--phase 366` | starts the console's sound clock at another place, 0 to 1465. Some places make the glitch miss |
| `--plain` | normal ares sound timing. The glitch misses there |
| `--stop 6200` | last video frame to play |

It runs slower than real time, because the glitch needs the exact (interpreter) mode.

## What the patch changes
**Sound timing, from console measurements in Accu64:**

| Part | Normal ares v148 | With the patch |
|---|---|---|
| Sound length register (AI_LENGTH) | counts in steps of 4 bytes | steps of 8. Counts bytes not fetched yet, and the chip fetches a little ahead |
| Playback speed | clock divider 1521, rounded to whole Hz | 1522, not rounded (about 0.07 % slower) |
| Sound starting from silence | no early start | takes the first 16 bytes almost at once |
| Sound clock | runs from power-on, takes 4 bytes every sample | starts when the game sets the sound speed, takes 8 bytes every second sample |
| Undefined sound chip instructions | ignored | the ones Accu64 measured work |
| Sound chip stops (BREAK) right after a status write | uses the new interrupt setting | uses the old one, as measured on a console |

**Two fixes only needed to run Accu64 itself:** the serial port's busy flag is cleared, and an access to unmapped addresses no longer freezes the machine. The 3:04 run gives the same log without them.

**The rest does not change emulation:** feeding in the input file, counters, logs, memory reading for the player.

Accu64 result: of 1,719 tests, the changed version passes 499 and fails 519, normal ares in the same mode passes 481 and fails 537. 701 are skipped in both. Three of the 18 new passes are about sound playback, the other 15 about sound chip instructions.

## What is still not exact
- Long sound chip copies and drawing time are as in normal ares.
- What happens when new sound arrives while the last samples still play is a guess.
- Where the sound clock stands at the start is not known for any real console. That is why `--phase` exists.

`host.cpp` can also write memory and load states. That was used for research. `play.py` never calls it.

## Licence
ares is by Near and the ares team and has its own licence (ISC, see `LICENSE` in its source). The patch is a change to ares, so the same licence applies to it: [LICENSE-ares.txt](../LICENSE-ares.txt).
