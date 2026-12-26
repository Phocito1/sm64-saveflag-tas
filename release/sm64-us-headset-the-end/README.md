# Super Mario 64 (US): from power-on to "The End" without fighting Bowser

**A tool-assisted run (TAS) whose last input is at 1:27.4. The game's "The End" screen follows about 5 seconds later.**
It uses controller input only, from power-on, with an empty save file.

- **It has only been run in an emulator, not on a console.** It needs a version of ares that we changed to match sound timing measured on real consoles ([what was changed](#what-was-changed-in-the-emulator)).
- **It may not count as a finish for everyone.** There is no Bowser fight, no Grand Star and no credits roll. The run opens a level menu that the developers left in the game and picks the ending from it. It is not a record claim.

## Where the time is saved
Both runs were played in the same emulator with the same settings. Times are in seconds.

| Section | US 1 Key TAS | This run | Saved | Why |
|---|---:|---:|---:|---|
| Power-on to castle grounds | 11.4 | 13.3 | -1.9 | choosing headset sound in the menu |
| Castle grounds to Vanish Cap level | 56.9 | 56.9 | 0.0 | same input as the 1 Key TAS |
| Vanish Cap level | 14.1 | 17.2 | -3.1 | the glitch, the wait for the menu, and the choice in it |
| Bowser in the Fire Sea and the second Bowser fight, with the way there and back | 97.8 | skipped | +97.8 | |
| Castle to Bowser in the Sky | 19.2 | skipped | +19.2 | |
| Bowser in the Sky and the last Bowser fight | 65.7 | skipped | +65.7 | |
| **Total** | **265.1 (4:25.1)** | **87.4 (1:27.4)** | **+177.7** | |

Timing: from power-on to the last controller input, counted in video frames at 59.826 per second (15,860 against 5,231). Rows are rounded, so they can differ from the total by 0.1.

**What this is compared with:** the older 1 Key TAS, resynced to the US version by rcombs. The published record, 4:18.983, is a newer run on the Japanese version and is timed in another emulator, so please don't subtract one from the other.

## What happens
1. The menu sets the sound to **Headset**.
2. In the Vanish Cap level, backward long jumps on the elevator build up a speed of about 3.4 million units per game frame.
3. Mario ends up so far to the left of the camera that the game calculates a stereo position it never expected.
4. The sound chip loses its command list and reads part of the **picture on screen** as commands.
5. A few spots in that picture, plus one sound sample, make it write 32 bytes of junk to one place in memory.
6. One of those bytes is the switch for the **hidden stage select**. Any value except 0 turns it on.
7. The menu opens when Mario leaves the level. Two presses go from stage 18 to 26 to 25, and Start loads "The End".

This is **memory corruption, not arbitrary code execution**. The main processor never runs anything we wrote.

## When to look in the video
Every picture shows the frame number and time.

| Time | Frame | What you see |
|---|---:|---|
| 0:13.3 | 797 | castle grounds |
| 1:10.2 | 4201 | Vanish Cap level |
| 1:23.5 | 4998 | full speed on the elevator |
| **1:23.7** | **5009** | **the byte is written. Nothing on screen shows it** |
| 1:27.3 | 5221 | the stage select opens |
| 1:27.4 | 5231 | last input |
| about 1:32 | - | the cake with "The End" (player time; the clock on the picture stops at the last input) |

The coloured bar and the MEM and BUF numbers on the last screen are the game's own debug displays. The same 32 bytes switch them on.

## Memory before and after
| Address | Name in the source | Before | After | Effect |
|---|---|---|---|---|
| 0x8032D588 | `gNmiResetBarsTimer` | 00 | 5A | none seen |
| **0x8032D58C** | **`gDebugLevelSelect`** | **00** | **F3** | **stage select on** (used) |
| 0x8032D590 | `D_8032C650` | 00 | 00 | none |
| 0x8032D594 | `gShowProfiler` | 00 | 67 | coloured bar |
| 0x8032D598 | `gShowDebugText` | 00 | 51 | MEM and BUF numbers |
| 0x8032D59C to 0x8032D5A7 | button codes for those displays | - | junk | none seen |

The glitch does not touch the save data in memory. The run only saves the headset setting, as the menu always does.

## What was tested
| Test | Result |
|---|---|
| Power-on to "The End" in the console-like setting, memory writes blocked | 3 of 3, at three sound timings close together |
| The main `.m64` in an emulator built only from the public source and our patch | 1 of 1, the second file 2 of 2 (one of them at a sound timing where the main file misses) |
| 15 sound clock positions spread over one sample | works at 10 of 15 |
| The same with the second file (`-b.m64`) | works at 11 of 15. At least one of the two works at 14 of 15 |
| Small differences between a console's two clocks, up to 30 parts per million | works at 7 of 11, second file at 6 of 11. At least one of the two works at 8 of 11 |
| 8 MB (Expansion Pak) | works |
| Same input with stereo instead of headset | no glitch, as expected |
| Normal ares v148 sound timing | **the glitch misses**, the run does not finish |
| A second emulator | not tested |
| Second check by another AI agent | A review by another AI agent is still running. A first check by a second agent replayed the main file from power-on at two sound timings, one near the video's and one far from it, and got the same frames. |
| Check by another person | not done yet |
| **Real console** | **not tested yet** |

## What was changed in the emulator
The ROM is unmodified and nothing writes to the game's memory. The base is ares v148, in its slower and more exact mode (interpreters).

| Part | Normal ares | Changed version |
|---|---|---|
| "How much sound is left" | counts in steps of 4 bytes | steps of 8. Counts bytes not fetched yet, and the chip fetches a little ahead |
| Playback speed | clock divider 1521, rounded | 1522, not rounded (about 0.07% slower) |
| Sound starting from silence | no early start | takes the first 16 bytes almost at once |
| Sound clock | runs from power-on, takes 4 bytes every sample | starts when the game sets the sound speed, takes 8 bytes every second sample |
| Undefined sound chip instructions | ignored | the ones measured on a console work. This run uses none |

The values come from console measurements in **Accu64**, a test program by Ridley Combs. The full patch and build steps are in the [emulator folder](../../emulator/README.md).

## Weak points
- The glitch depends on sound timing. Where a console's sound clock stands can differ from console to console and maybe from power-on to power-on.
- Other timings in the changed emulator are still not exact, above all long sound chip copies and drawing time.
- So the numbers above are **not** a success rate for a console. It may need several attempts, the second file, or a new input file.
- Flash cartridges are not tested.
- **Don't try this on a cartridge with saves you want to keep.** The glitch is not meant to touch them, but a miss could write somewhere else.

## Files
| File | What it is |
|---|---|
| `sm64-us-headset-the-end.m64` | the input file, one entry per controller read |
| `sm64-us-headset-the-end-b.m64` | the same run with other presses in the menu, for other sound clock positions |
| `sm64-us-headset-the-end.mp4` | recording from power-on to "The End", with the controller shown. Too large for git, so it is attached to the GitHub release |
| `README.md` | this text |

**To replay it:** see the [emulator folder](../../emulator/README.md). US version, SHA-1 `9bef1128717f958171a4afac3ed78ee2bb4e86ce` (no ROM included), empty save, no Expansion Pak, power-on start. Mupen64 opens this file type, but it does not emulate the part of the sound chip that the glitch needs.

**Every detail,** with addresses and pixels: [SUMMARY.md](../../research/SUMMARY.md#the-glitch-step-by-step).

## Credit
- **StevenNL2000** described the headset sound glitch first. **rcombs** and StevenNL2000 are credited with a credits warp shown in November 2026, which reportedly needed a modified save.
- The start of the run uses input from the 1 Key TAS by **Tyler Kehne, MKDasher, sonicpacker, Snark, SilentSlayers, Gahne D., Eru, ToT, Plush and sm64expert** ([TASVideos 3264M](https://tasvideos.org/3264M)), resynced to the US version by **rcombs** ([user file](https://tasvideos.org/UserFiles/Info/37135408704300908)). Licence: [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/). We cut it, joined it with our input and shifted it in time.
- **Accu64** by Ridley Combs supplied the console measurements.
- The game's source comes from the SM64 decompilation project, the emulator is **ares**.

**How AI was used:** a person set the goal and the rules. An AI (Claude) did the research, wrote the scripts, ran the input searches and wrote this text. The new part is how the glitch is aimed at the stage select. We found no earlier use of the glitch for that, but we cannot rule it out.
