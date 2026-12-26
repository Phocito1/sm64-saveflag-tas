# Super Mario 64 (US): skipping both keys with the headset sound glitch

**A tool-assisted run (TAS) that finishes the game in 3:04.4, about 81 seconds faster than the US 1 Key TAS it is compared with here.**
It uses controller input only, from power-on, with an empty save file.

**It has only been run in an emulator, not on a console.** It needs a version of ares that we changed to match sound timing measured on real consoles ([what was changed](#what-was-changed-in-the-emulator)). In normal ares the glitch misses. It is not a record claim.

## Where the time is saved
Both runs were played in the same emulator with the same settings. Times are in seconds.

| Section | US 1 Key TAS | This run | Saved | Why |
|---|---:|---:|---:|---|
| Power-on to castle grounds | 11.4 | 13.3 | -1.9 | choosing headset sound in the menu |
| Castle grounds to Vanish Cap level | 56.9 | 56.9 | 0.0 | same input as the 1 Key TAS |
| Vanish Cap level | 14.1 | 16.4 | -2.3 | setting up the glitch |
| Castle grounds to castle lobby | 7.1 | 13.8 | -6.7 | Mario comes out slowly and climbs out of the moat |
| Lobby and basement to Bowser in the Fire Sea | 20.4 | skipped | +20.4 | key not needed |
| Bowser in the Fire Sea | 18.4 | skipped | +18.4 | key not needed |
| Second Bowser fight | 35.8 | skipped | +35.8 | key not needed |
| Back through the basement | 10.2 | skipped | +10.2 | |
| Short trip into Dire, Dire Docks | 5.9 | skipped | +5.9 | |
| Castle to Bowser in the Sky | 19.2 | 18.2 | +0.9 | goes straight to the upstairs door |
| Bowser in the Sky | 28.6 | 28.6 | 0.0 | same input as the 1 Key TAS |
| Last Bowser fight, to the last input | 37.1 | 37.1 | 0.0 | same input as the 1 Key TAS |
| **Total** | **265.1 (4:25.1)** | **184.4 (3:04.4)** | **+80.7** | |

Timing: from power-on to the last controller input, counted in video frames at 59.826 per second (15,860 against 11,030). Rows are rounded, so they can differ from the total by 0.1.

**What this is compared with:** the older 1 Key TAS, resynced to the US version by rcombs. Its file says it took 4:24.32 on a console. The published record, 4:18.983, is a newer run on the Japanese version and is timed in another emulator, so please don't subtract one from the other.

## What happens
1. The menu sets the sound to **Headset**.
2. In the Vanish Cap level, backward long jumps on the elevator build up a speed of about 3.4 million units per game frame.
3. Mario ends up so far to the left of the camera that the game calculates a stereo position it never expected.
4. The sound chip loses its command list and reads part of the **picture on screen** as commands.
5. Four spots in that picture tell it to copy 2,120 bytes of **its own program code** over the save data in memory.
6. One of those bytes happens to unlock the upstairs door. Mario walks in and goes to Bowser in the Sky.

This is **save data corruption, not arbitrary code execution**. The copied code is never run.

## When to look in the video
Every picture shows the frame number and time.

| Time | Frame | What you see |
|---|---:|---|
| 0:13.3 | 797 | castle grounds |
| 1:10.2 | 4201 | Vanish Cap level |
| 1:23.7 | 5010 | full speed on the elevator |
| **1:23.9** | **5021** | **the save data is overwritten. Nothing on screen shows it** |
| 1:26.6 | 5183 | castle grounds, now with low water in the moat |
| 1:47.9 | 6457 | through the upstairs door without a key |
| 1:58.7 | 7101 | Bowser in the Sky |
| 2:27.3 | 8811 | last Bowser fight |
| 3:04.4 | 11030 | last input |
| about 8:08 | - | "The End" appears, after the credits (player time; the clock on the picture stops at the last input) |

## The save file before and after
Save file A in memory, as the glitch leaves it.

| | Before | After |
|---|---|---|
| Upstairs door | locked | **unlocked** (used) |
| Moat | full | **drained** (used) |
| Basement door | locked | unlocked |
| Both Bowser keys | no | yes |
| Dire, Dire Docks painting | normal | moved back |
| Six other locked doors | locked | unlocked |
| Stars | 0 | 39 |
| Lost cap | none | marked as lost |
| Raw flags at 0x80207708 | 00000000 | 2021FFF0 |

All four save files and the menu settings are overwritten in the same moment (0x80207700 to 0x802078FF). **Don't try this on a cartridge with saves you want to keep.**

## What was tested
| Test | Result |
|---|---|
| Power-on to the credits in the console-like setting, memory writes blocked | 5 of 5, at four different sound timings |
| The `.m64` file in this folder, in that setting | 1 of 1, played on through the whole credits |
| 15 sound clock positions spread over one sample | works at 9 of 15 |
| Small differences between a console's two clocks, up to 30 parts per million | works at 8 of 11 |
| Slightly slower cartridge access | works in some cases, fails in others |
| With the two partner files (`-b`, `-c`): at least one of the three | works at 14 of 15 positions |
| 8 MB (Expansion Pak) | save data overwritten as planned, not played to the end |
| Same input with stereo instead of headset | no glitch, as expected |
| Normal ares v148, default setting (recompilers) | **the glitch misses**, the run does not finish |
| Normal ares v148, interpreters | **the glitch misses**, the run does not finish |
| A second emulator | not tested |
| Second check by another AI agent, with its own player and its own version of the sound timing | confirmed: same frames, reaches the credits |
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

- **Why it matters:** the game uses "how much sound is left" to size its sound work, and that decides which pixels the glitch reads.
- **Where the values come from:** console measurements in **Accu64**, a test program by Ridley Combs. Of 1,719 tests, the changed version passes 499 and fails 519, normal ares in the same mode passes 481 and fails 537. 701 are skipped in both. Three of the 18 new passes are about sound playback, the other 15 about sound chip instructions.
- **What cannot be known beforehand:** where the sound clock stands within one sample. A console has two separate clocks, so this can differ from console to console and maybe from power-on to power-on.
- **What is still a guess:** what happens when new sound arrives while the last samples still play.
- Two small fixes were needed to run Accu64 itself. The run gives the same result without them.
- The rest only feeds in the input file, writes logs and records the video. The full patch and build steps are in the [emulator folder](../../emulator/README.md).

## Weak points
- The glitch depends on sound timing. Other timings in the changed emulator are still not exact, above all long sound chip copies and drawing time.
- So the numbers above are **not** a success rate for a console. A real console may need several attempts, or a different input file.
- Flash cartridges are not tested.

## Files
| File | What it is |
|---|---|
| `sm64-us-headset-door-skip.m64` | the input file, one entry per controller read |
| `sm64-us-headset-door-skip-b.m64`, `-c.m64` | the same run with other presses in the menu, for other sound clock positions |
| `sm64-us-headset-door-skip.mp4` | full recording from power-on to "The End", with the controller shown. Too large for git, so it is attached to the GitHub release |
| `README.md` | this text |

**To replay it:** see the [emulator folder](../../emulator/README.md). US version, SHA-1 `9bef1128717f958171a4afac3ed78ee2bb4e86ce` (no ROM included), empty save, no Expansion Pak, power-on start.
Mupen64 opens this file type, but it does not emulate the part of the sound chip that the glitch needs.

**Every detail,** with addresses and pixels: [SUMMARY.md](../../research/SUMMARY.md#the-glitch-step-by-step).

## Credit
- **StevenNL2000** described the headset sound glitch first. **rcombs** and StevenNL2000 are credited with a credits warp shown in November 2026, which reportedly needed a modified save.
- The start of the run, Bowser in the Sky and the last fight use input from the 1 Key TAS by **Tyler Kehne, MKDasher, sonicpacker, Snark, SilentSlayers, Gahne D., Eru, ToT, Plush and sm64expert** ([TASVideos 3264M](https://tasvideos.org/3264M)), resynced to the US version by **rcombs** ([user file](https://tasvideos.org/UserFiles/Info/37135408704300908)). Licence: [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/). We cut it, joined it with our input and shifted it in time.
- **Accu64** by Ridley Combs supplied the console measurements.
- The game's source comes from the SM64 decompilation project, the emulator is **ares**.

**How AI was used:** a person set the goal and the rules. An AI (Claude) did the research, wrote the scripts, ran the input searches and wrote this text. The new part is how the glitch is aimed: which pixels, which sounds, and the route after it. We found no earlier use of the glitch for the save flags, but we cannot rule it out.
