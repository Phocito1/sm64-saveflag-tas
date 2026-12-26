# What we have found so far

Updated 2026-12-26, evening. A summary for people. Evidence and file list: [INDEX.md](INDEX.md).
Super Mario 64, US version, unmodified ROM. The runs are tool-assisted (TAS), not human play. AI agents did the research, the scripts and the input searches.

**Contents:** [In short](#in-short) · [The two runs](#the-two-runs-that-matter) · [How it works](#how-it-works) · [Key frames](#key-frames) · [Memory](#which-memory-is-overwritten) · [Step by step](#the-glitch-step-by-step) · [Our emulator](#what-we-changed-in-the-emulator) · [Console and other emulators](#console-and-other-emulators) · [Open points](#what-is-still-open) · [What failed](#what-did-not-work) · [Older runs](#older-runs) · [Credit](#credit) · [Check it yourself](#check-it-yourself)

## In short
- A sound glitch lets us overwrite a small part of the game's memory with controller input alone.
- Aimed at the **save data**, it opens the upstairs door without keys: **3:04.4**, with the normal last Bowser fight.
- Aimed at the **hidden stage select**, it goes straight to "The End" without Bowser: **1:27.4**. This one is new.
- Both start at power-on with an empty save and use controller input only.
- Both work in our closest copy of a console's sound timing. **Neither has run on a console or in a second emulator program.** In normal ares both miss.

## The two runs that matter
Time = last input, in video frames from power-on, divided by 59.826.

| | Door skip | Straight to The End |
|---|---|---|
| File | `runs/console_run_3.json` | `runs/direct_run_10.json` |
| Time | **3:04.4** (frame 11030) | **1:27.4** (frame 5231) |
| Ending | Bowser in the Sky, last Bowser, credits | "The End" screen, with debug text over it. No Bowser, no credits |
| Works at 15 sound clock positions, spread evenly | 9 of 15 | 10 of 15 |
| Works with small differences between a console's two clocks | 8 of 11 | 7 of 11 |
| With partner files (same run, other menu presses) | 14 of 15 positions with `console_run_4` and `_5` | 14 of 15 positions with `direct_run_12` |
| With 8 MB (Expansion Pak) | the write works | works, reaches The End |
| Checked with a separate player | 5 of 5 plays, at 4 timings | 3 of 3 plays, at 3 timings close together |
| Same input with stereo sound | nothing happens | nothing happens |
| Independent review | **done, confirmed** in the emulator | running |
| Video and write-up | [release folder](../release/sm64-us-headset-door-skip/README.md) | [release folder](../release/sm64-us-headset-the-end/README.md) |

- **Compared with the US 1 Key TAS** (resynced by rcombs, 4:25.1 in the same emulator setting), the door skip saves 80.7 seconds. The table by section is in the release folder.
- **Do not subtract from the published record of 4:18.983.** That run is on the Japanese version and is timed in another emulator.
- **Does the short one count?** It reaches the end from power-on, so it counts for this project. Other people may not accept the stage select as a finish.
- **Partner files** are the same run behind slightly different menu presses. They shift the sound, so they fill gaps of the main file. Nobody can know beforehand which one a console needs.

All runs worth keeping, with grades and checksums: [run library](../runs/library/README.md).

## How it works
1. In the menu, the sound is set to **Headset**. This costs about 2 seconds, and nothing works without it.
2. In the level under the moat (Vanish Cap), Mario builds up enormous speed and ends far to the left of the camera.
3. The game then calculates a stereo position that is out of range. The sound chip loses its command list and reads **part of the picture on screen** as commands.
4. With the right picture and the right sounds, those commands write to a place in memory that helps us.
5. Door skip: the save data now says that the upstairs door is unlocked, and Mario walks to Bowser in the Sky. Short run: the hidden stage select opens, and we pick stage 25, "The End".

This is **memory corruption, not arbitrary code execution**: the main processor never runs anything we wrote.

## Key frames
Every picture in our videos shows a frame number and a clock. Trust that number: the time bar of a player can be a little off.

**Door skip (`console_run_3`)**

| Frame | Clock | What happens |
|---|---|---|
| 797 | 0:13.32 | Castle grounds load. Headset sound was chosen before this |
| 4201 | 1:10.22 | Vanish Cap level loads |
| 4867 to 5009 | 1:21.35 to 1:23.73 | Backward long jumps on the elevator. The speed grows by half with each jump |
| 5010 | 1:23.74 | Speed -3,407,892 per game frame. Normal running speed is about 32 |
| 5017 | 1:23.86 | Mario leaves the ground, 78,168 units left of the camera's centre line. The limit is 79,200 |
| **5019** | **1:23.89** | **B is pressed and he bounces off a wall. 128,067 units to the left: the only game frame out of range** |
| 5020 | 1:23.91 | Two notes carry the bad value |
| **5021** | **1:23.93** | **The sound chip copies 2,120 bytes of its own program over the save data.** Nothing on screen shows it |
| 5022, 5023 | 1:23.94, 1:23.96 | The next two sound tasks go wrong too, 32 bytes each. After that the sound is normal |
| 5183 | 1:26.63 | Castle grounds again, now with low water in the moat |
| 6010 | 1:40.46 | Castle lobby loads |
| 6457 | 1:47.93 | Castle upstairs loads. **The changed flag has opened the door** |
| 7101 | 1:58.69 | Bowser in the Sky loads |
| 8811 | 2:27.28 | Last Bowser fight loads |
| 11030 | 3:04.37 | Last input |
| 11036 | 3:04.47 | Grand Star |
| 12518 | 3:29.24 | Credits |

**Straight to The End (`direct_run_10`)**

| Frame | Clock | What happens |
|---|---|---|
| 797 | 0:13.32 | Castle grounds load |
| 4201 | 1:10.22 | Vanish Cap level loads |
| 4855 to 4997 | 1:21.15 to 1:23.53 | Backward long jumps on the elevator, as in the door skip |
| 4998 | 1:23.54 | Speed -3,407,806 per game frame |
| **5007** | **1:23.69** | **B is pressed and he bounces off a wall. 128,947 units left of the camera's centre line: the only game frame out of range** |
| 5008 | 1:23.71 | Two notes carry the bad value |
| **5009** | **1:23.73** | **The sound chip writes 32 bytes from 0x8032D588. The debug byte at 0x8032D58C changes from 0 to F3** |
| 5010, 5011 | 1:23.75, 1:23.76 | The next two sound tasks go wrong too, 32 bytes each. After that the sound is normal |
| 5221 | 1:27.27 | The stage select opens |
| 5227 | 1:27.37 | One press moves it from stage 18 to 26 |
| 5231 | 1:27.44 | Last input: one step down to stage 25, and Start. "The End" loads |

## Which memory is overwritten
### Door skip
One copy at frame 5021: **0x80207398 to 0x80207BDF**, 2,120 bytes. It equals the sound chip's own program byte for byte.

| Address | What it is | Effect |
|---|---|---|
| 0x80207398 to 0x802076FF | end of `gGfxSPTaskYieldBuffer` | scratch memory of the graphics chip |
| **0x80207700 to 0x802078FF** | **`gSaveBuffer`: all four save files and the menu data** | see below |
| 0x80207900 to 0x80207BDF | start of `gGfxSPTaskStack` | scratch memory of the graphics chip |

Save file A:

| Address | What it is | Before | After |
|---|---|---|---|
| 0x80207700, 0x80207704 | place of a lost cap | 0 | E8810F0E, E8820F0F |
| **0x80207708** | **the flags** | **00000000** | **2021FFF0** |
| from 0x8020770C | stars of the courses | 0 | 38 stars, plus 1 from the flags: **39** |

What the flags mean (names from `save_file.h`):

| Bit | Meaning | Used? |
|---|---|---|
| 0x00000080 | upstairs door unlocked | **yes, this opens the way** |
| 0x00000200 | moat drained | **yes, our way back into the castle needs it** |
| 0x00000010, 0x00000020 | both keys | no |
| 0x00000040 | basement door unlocked | no |
| 0x00000100 | Dire, Dire Docks painting moved back | no |
| 0x00000400 to 0x00008000 | six more doors unlocked | no |
| 0x00010000 | cap on the ground somewhere | no |
| 0x00200000, 0x20000000 | no name in the source | no |

**Two side writes**, 32 bytes each: 0x80006B18 at frame 5022 (depth buffer, drawn over every frame) and 0x5B6318 at frame 5023 (above 4 MB, so nothing is there without the Expansion Pak). We saw no effect.

### Straight to The End
One write at frame 5009: **0x8032D588 to 0x8032D5A7**, 32 bytes of calculated sound data.

| Address | Name in the source | Before | After | Effect |
|---|---|---|---|---|
| 0x8032D588 | `gNmiResetBarsTimer` | 00 | 5A | none seen. It only matters while the reset button is held |
| **0x8032D58C** | **`gDebugLevelSelect`** | **00** | **F3** | **switches on the stage select** left over from development. Any value except 0 works |
| 0x8032D590 | `D_8032C650` | 00 | 00 | none |
| 0x8032D594 | `gShowProfiler` | 00 | 67 | draws the coloured bar |
| 0x8032D598 | `gShowDebugText` | 00 | 51 | draws the memory numbers (MEM, BUF) |
| 0x8032D59C to 0x8032D5A7 | button codes for those two displays | - | junk | none seen |

The save flags stay 0, and the sound stays on. That is why the bar and the numbers are drawn over "The End".

**Two side writes**, 32 bytes each: 0x80020000 at frame 5010 (depth buffer, drawn over every frame) and 0x851040 at frame 5011 (above 8 MB, so nothing is there on any console).

## The glitch step by step
Numbers from `console_run_3` (door skip), played from power-on and logged. Full notes: [S-20](S-20-program-copy-write.md). The short run is the same up to step 6; its own numbers are below.

**1. The pan value goes below zero.** The game works out left and right with `pan = 0.5 + x / (6 * z)` (`src/audio/external.c:1200`). It limits z to 22,000 but forgets to limit x. With x = -128,067 the pan is -0.470. Allowed is 0 to 1.

**2. A table is read outside its limits.** Pan times 10 is the index into a table of 10 entries (`src/audio/synthesis.c:1442-1449`). Here it is **-4**. The two values read there are 0x8033 and 0xD19E. They should be tiny delays of 0 to 0x40 bytes.

**3. The sound chip wipes its own memory.** For a new note the game sends "clear 0xD19E bytes". The chip has only 0x1000, and the loop has no check (`rsp/audio.s:311-339`), so everything becomes zero.

**4. The rest of the list does nothing.** The addresses of all command routines were in that memory. The last 374 of 739 commands are lost.

**5. At the end of the list the chip reads far too much.** "Bytes left minus 1" is -1, which the chip takes as the largest possible copy. Only the last row stays: end of the list + 0x1FD808 = 0x1D1C18 + 0x1FD808 = **0x3CF420**.

**6. That address is inside the picture:** second screen buffer, line 168, 16 pixels from the left.

**7. Four places in the picture aim the write.** They show the brown stone wall in front of the camera.

| Pixels at | Value | Decides |
|---|---|---|
| line 168, x 16 | 62D95AD7 62D95AD7 | the "command" |
| line 173, x 122 | 5253 | which routine runs: 0x250, `cmd_SAVEBUFF`, a plain copy from chip to memory |
| line 168, x 164 | 214718C5 | the target: 214718C5 + D95AD7 = 2220739C, used as **0x207398** |
| line 174, x 129 | 1085, 0843 | source and size: **the chip's program memory**, 2,120 bytes |

**8. The copy.** One bit in the source value selects program memory instead of data memory. So the save flags are filled with a **sound chip instruction**, 2021FFF0. The same bytes come out every time.

**9. The task ends normally**, and the game goes on.

**The short run (`direct_run_10`)**

Same steps 1 to 6, with x = -128,947, table index -4 and the same two values 0x8033 and 0xD19E. The list ends at 0x1D1FB0, so the last row starts at 0x1D1FB0 + 0x1FD808 = **0x3CF7B8**: second screen buffer, line 169, 156 pixels from the left. After the wipe 733 of the list's 854 commands do nothing.

| Pixels at | Value | Decides |
|---|---|---|
| line 169, x 156 | 73197B19 73197317 | the "command" |
| line 174, x 279 | 2881 | which routine runs: 0x880, inside `cmd_RESAMPLE`, the routine that changes the pitch of a sound |
| line 169, x 158 and line 170, x 18 | 73197317 + 631962D9 = D632D5F0 | the target. Only the last 24 bits count: **0x32D5F0** |
| offset 0xFE2 of the row | 28C3, ends in 3 | lets one sound sample replace the last byte of the target: F0 becomes 8C. The chip drops the low 3 bits, so it writes at **0x32D588** |

The routine runs for 33,445 instructions and then stores its 32 bytes. They are pitch calculations on pixels and leftovers of earlier sounds. So this write needs the right list end, the right picture **and** the right sound, but the bytes themselves hardly matter: almost any value opens the menu. Details: [S-18](S-18-solve-mute-write.md).

**Two kinds of write**

| | Program copy (door skip) | Calculated junk (short run, older runs) |
|---|---|---|
| Where the bytes come from | the chip's own program, always the same | about 520 rounds of sound code (205 in the oldest run) on pixels and leftovers of earlier sounds |
| What must fit | end of the list and picture | the same, plus the leftovers |
| Details | above | [glitch-detail-v3.md](glitch-detail-v3.md) |

## What we changed in the emulator
Base: ares v148 in its slower, more exact mode (interpreters). The game is untouched. We call this version **cm** ([S-16](S-16-console-model.md)).

| Part | Normal ares | cm |
|---|---|---|
| "How much sound is left" | steps of 4 bytes | steps of 8. Counts bytes not fetched yet, and the chip fetches a little ahead |
| Playback speed | clock divider 1521, rounded | 1522, not rounded (about 0.07% slower) |
| Sound starting from silence | no early start | takes the first 16 bytes almost at once |
| Sound clock | runs from power-on, takes 4 bytes every sample | starts when the game sets the sound speed, takes 8 bytes every second sample |
| Undefined sound chip instructions | ignored | the ones measured on a console work. Both runs use none at the settings of the videos |

- **Source:** console measurements in **Accu64** by Ridley Combs, a test program. Of 1,719 tests, cm passes 499 and fails 519, normal ares in the same mode passes 481 and fails 537. 701 are skipped in both. Three of the 18 new passes are about sound playback, the other 15 about sound chip instructions. ([S-15](S-15-accu64-sound-model.md))
- **Why it matters:** the game sizes its sound work by "how much sound is left", and that decides which pixels the glitch reads.
- **Cannot be known beforehand:** where the sound clock stands within one sample (see below).
- **Still a guess:** what happens when new sound arrives while the last samples still play.
- **Known to be inexact:** long sound chip copies, drawing time, and some general timing.
- Two small fixes were needed to run Accu64 itself. The door skip gives the same result without them.

**Correction: "9 of 9 timings" said too much.** We used to test 9 positions of the sound clock close to one point, because we thought a console always starts there. The reviewer showed that it does not. A console has one clock for the processor and one for video and sound. A difference of only 5 parts per million can move the start by more than half a sample, and over 84 seconds it adds up to about 13 samples.

So we now use two fairer tests: 15 positions spread evenly over one sample, and 11 clock differences from -30 to +30 parts per million in the reviewer's own version of the sound timing. The door skip misses at -20, +5 and +20. The short run misses at -30, -20, +5 and +20. Neither number is a success rate for a console.

## Console and other emulators
### What should be the same everywhere
Steps 1 to 4 use only the game's own code and data, so they should happen on every correct machine with the US ROM. Step 5 should too, by the documentation, but we know of no console test for that kind of copy.

### What can differ
The write is right only if the **end of the list** and the **picture** fit at the same moment. Both depend on time.

| What differs | Why | Effect |
|---|---|---|
| **Length of the command list** | a few clock ticks can move "how much sound is left" over a rounding edge (`external.c:726, 757-765`) | other pixels are read. **Main reason it fails elsewhere** |
| **Which picture is in the buffer** | our emulator gives the graphics chip no drawing time | other pixels. In BizHawk the glitch comes one sound frame later, on the next picture |
| **Menus one frame longer or shorter** | boot and loading time | the game uses its other sound buffer, and the list end is wrong. `console_run_4` and `_5` are meant for this case |
| **Lag** | real drawing takes time | shifts sound against movement |
| **Cartridge speed** | copies from the cartridge take part in the timing | one extra clock per copy: run 3 misses, run 4 hits |
| **Difference between two clocks** | a console has separate clocks for the processor and for video and sound | moves the sound clock against the game. Consoles differ, and the same one may not repeat itself |
| **Jump to an address that is not a multiple of 4** | step 7 jumps to 0x5253. Our emulator uses 0x250. We found no document that says what the real chip does | step 7 could fail completely |
| **The very long copy with gaps** | step 5. Documented, but we know of no console test | step 6 could give other bytes |
| **Memory above 4 MB** | real memory with the Expansion Pak, usually zeros without it | can matter for the later sound tasks |
| **Cache of the main processor** | it may hold an old copy of the bytes and write it back | the change could be lost |
| **Save chip** | the input assumes an empty save | erase the save first |

### What to review on each platform
| Platform | What we know | What to do |
|---|---|---|
| **ares, normal settings** | the door skip misses in both modes, the short run in the one we tried (interpreters) | use cm |
| **BizHawk (Ares64 core)** | our older runs fail. The two runs above are **not tested** there | test both |
| **Mupen64-rr-lua** | does not do long copies into the sound chip correctly | nothing. A result there says nothing about this glitch |
| **Emulators with "high level" sound** | they replace the sound chip's program (general knowledge, not tested) | not suitable |
| **Real console, 4 MB** | never tested. Others reportedly showed a related headset glitch from a modified save, about 3 successes in 30 attempts (secondhand, [prior-art.md](prior-art.md)) | run 3 first, then 4, then 5. Expect a success rate, not a sure result |
| **Flash cartridge** | choosing headset writes to the save chip. We don't know whether any flash cartridge copies the delay of that write | compare with an original cartridge |
| **Real console, 8 MB** | in the emulator, the write of the door skip also works with 8 MB | test separately |
| **Japanese version** | same delay code in the source, and the same right delay by a published table | we have no Japanese ROM |
| **European and Shindou versions** | the code limits the pan (`playback.c:43-59`) | probably dead. From the source only |

### Checklist for a new platform
Use an outside probe. Code added to the game changes the timing.

*Without the game:*
1. **Odd jump.** Let the sound chip jump to 0x5253. It must drop the high bits (0x253) and run the instruction at 0x250.
2. **Long copy.** Copy to chip address 0x380 from any address E with length value 0xFFFFFFFF. Afterwards chip byte `a` must equal memory byte `E + 0x1FD808 + ((a - 0x380) mod 0x1000)`, for all 4096 bytes.

*With the game and `console_run_3`:*

3. **Is the machine repeatable?** Log "how much sound is left" and the size of every command list up to the glitch, over at least 10 power-ons. If they differ, no fixed input file can work every time.
4. **Pan bug.** Two notes with delays 0x8033 and 0xD19E. Ours are at 0x801D6B40 and 0x801D6FC0.
5. **Wipe.** The chip's data memory is all zero after the clear command.
6. **List end.** Start 0x1D0500, 5912 bytes, end 0x1D1C18.
7. **Picture.** 0x803CF420 starts with `62D95AD7 62D95AD7`.
8. **Write.** 2,120 bytes to 0x207398, from chip address 0x1080.
9. **Flags.** 0x80207708 is 2021FFF0. Our input afterwards needs the upstairs door bit (0x80) **and** the drained moat (0x200).
10. **Survival.** Watch at least 5,000 more frames.

If step 1 fails, hits like ours are out, but others may work. If step 2, 4 or 5 fails, this way is closed. Other values than ours from step 6 on are **not a failure**: they are the new target for a search.

## What is still open
1. **A real console, and a second emulator program.** This is the most important point.
2. **An independent review of the short run.** A review by another AI agent is still running. A first check by a second agent replayed the main file from power-on at two sound timings, one near the video's and one far from it, and got the same frames. The door skip has passed its own ([review](reviews/S-15-17-review.md)): 38 plays from power-on, 6 of them up to the credits. Five of those had the same frames and one was two frames earlier.
3. **More speed.** Two better setups exist, each still without a useful hit: reaching the glitch 0.6 seconds earlier ([S-05](S-05-setup.md)), and leaving the Vanish Cap level 2.2 seconds earlier ([S-07](S-07-exit.md)).
4. **A sturdier stage select write.** A write that starts 16 bytes earlier would also switch the sound off, so later broken sound tasks could not stop the game. It works when forced in memory ([S-13](S-13-direct-ending.md)). No input does it yet.
5. **Is it new?** StevenNL2000 and Ridley Combs use the same sound glitch to run their own code. We found nobody using it for the save flags or the stage select. That is not proof.

## What did not work
| Idea | Result |
|---|---|
| Jump straight to the credits ([H-0003](H-0003-write-to-credits.md)) | works when forced, but the exact bytes are too unlikely to hit by input |
| Break the normal level order with legal inputs ([N-03](N-03-state-machine.md)) | no new way found |
| Make the main processor corrupt memory by extreme speed ([N-02](N-02-cpu-corruption.md), [N-08](N-08-cpu-extreme.md)) | nothing useful in 3,048 trials at extreme positions |
| Use the wrong 3D model in the Vanish Cap level ([H-0004](H-0004-stale-vcutm-model.md)) | crashes the game, cannot be steered |
| Trigger the glitch on the castle grounds ([H-0002](H-0002-early-trigger.md)) | not enough speed without the elevator |

## Older runs
Kept for the record. The two console runs are the only ones here made for cm.

| Run | Time | What it taught us |
|---|---|---|
| `runs/saveflag_run_v1.json` | 4:37 | the method works from start to finish, with a 70 second pause after the glitch |
| `runs/final/saveflag_run_v2_checked.json` | 4:15 | better way from the moat to the castle |
| `runs/final/saveflag_run_v3_checked.json` | 3:04.2 | no pause. Depends on an emulator error |
| `runs/saveflag_run_rf_3.json` | 3:04.0 | made for sound rounded down, which a console does not do |
| `runs/final/saveflag_run_ac2_checked.json` | 3:14.0 | works in all four normal ares settings, but hardly in cm |
| `runs/saveflag_run_rf_4.json` | 3:13.8 | works at some timings of cm |
| `runs/console_run_1.json` | 3:13.8 | first run found for cm |
| `runs/console_run_2.json` | 3:04.7 | first fast run for cm |
| `runs/stagesel_direct_1.json` | 1:26.8 | first run straight to "The End". Works only in the fast mode of normal ares |

## Credit
- **StevenNL2000** described the headset sound glitch first. **rcombs** and StevenNL2000 are credited with a credits warp shown in November 2026, which reportedly needed a modified save ([prior-art.md](prior-art.md)).
- **Ridley Combs** made Accu64, whose console measurements corrected our sound timing.
- The start of our runs, Bowser in the Sky and the last fight use input from the 1 Key TAS by Tyler Kehne, MKDasher, sonicpacker, Snark, SilentSlayers, Gahne D., Eru, ToT, Plush and sm64expert, resynced to the US version by **rcombs**.
- Our part: aiming the write, steering picture and sound to hit it, and the route after it.

## Check it yourself
Two ways. The first needs this repository, the [emulator folder](../emulator/README.md) and the `.m64` files:
```
python emulator/play.py <your ROM.z64> release/sm64-us-headset-door-skip/sm64-us-headset-door-skip.m64
python emulator/play.py <your ROM.z64> release/sm64-us-headset-the-end/sm64-us-headset-the-end.m64
```
The second uses our research setup:
```
external\venv\Scripts\python.exe verify\mine_cm.py runs/console_run_3.json runs/final/my_check.txt 0
external\venv\Scripts\python.exe verify\mine_direct.py runs/direct_run_10.json runs/final/my_check_direct.txt 0 7500
```
Both play from power-on and block every memory write. The 0 after the log file is the timing shift.
Expected for the first: last input at frame 11030, Grand Star at 11036, credits at 12518. For the second: last input at 5231, then level 25.
