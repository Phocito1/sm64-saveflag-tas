---
id: S-17
title: Runs that survive the corrected sound unit
level: L4 in one emulator family (changed research core), see "Limits"
version: us
status: open. Complete input-only runs exist that work in the best console model at every tested phase inside its measuring error. No console test
time_saved_estimate: Grand Star 4830 VI (about 80 s) before the published US 1 Key movie in the same model (cm 0), same timing method
---

> **After review (2026-12-26, [review](reviews/S-15-17-review.md)):** the runs are upheld in the changed research core. Weakened: on an even grid run 3 works at 9 of 15 phases (not "17 of 24"), and menu head 1.14 keeps buffer 0 in 11 of 13 surveyed phases (not 11 of 12). New: run 3 also writes the flags with 8 MB, and at 8 of 11 crystal offsets from -30 to +30 ppm.

US ROM only (SHA-1 9bef1128717f958171a4afac3ed78ee2bb4e86ce). 4 MB, empty EEPROM. 2026-12-26.
VI = video frame from power-on, about 60 per second. Poll = controller read, about 30 per second.
**Timing method: VI from power-on to the last controller input, and to the Grand Star.** Not the TASVideos or RTA method.

## Claim

An input file that uses controller input only reaches the ending with the glitched save flags in the sound model that S-16 calls best (`cm`), and does not depend on one sound clock phase.

**Disproved if** no file works at `cm 0` and at the phases inside the measuring error (30 Count each way), or if hits found from states fail from power-on. Neither happened.
**Budget:** 5 hours, 8 processes.

## Results

1. **`runs/console_run_3.json` reaches the credits in model `cm` at `cm 0` and at all 8 other phases tested inside the measuring error** (30 Count each way), and also at 733, 1099 and `cmg 0`. Last input VI 11030, Grand Star 11036. Flags 2021fff0, 39 stars. 2 of 2 plays at `cm 0`. Level L4 in the research core of S-16.
   Outside the measuring error it depends on the phase: over all 24 phases tested it works at 17 (12 of the 24 were watched to VI 5400 only).
2. **`runs/console_run_4.json` and `console_run_5.json` are the same run behind two other menu inputs.** They work at 6 of the 7 phases where run 3 fails. Only phase 300 is not covered by any of the three.
3. **`runs/console_run_6.json` has fast flags and reaches the credits in both con12 and con28**, the two models named in the task. S-16 has since replaced both. At `cm 0` it writes nothing, so it is not a console candidate.
4. `runs/console_run_1.json` is the most widely working file over the models (cm at 0, 30, 366, 733 and 1099, cmg, con12, con28, ii8), but it has the slow flags 4a17278e and fails at phase 1435. Last input VI 11596, Grand Star 11602.
5. `runs/console_run_2.json` was the first fast hit. Run 3 replaces it.

## Why the library runs failed, and what changed

1. **Which sound buffer is in use decides everything.** The derail has to happen while command buffer 0 is in use (list ends 0x1D1xxx). That depends on whether the boot and menus took an even or odd number of video frames, and this differs by one frame between sound models. Menu head 2.6 (S-12) puts con28 in the wrong buffer, where the known pictures do not hit. `scripts/cs_heads.py`, `runs/cs/heads.*.jsonl`.
2. **Head 1.14 keeps buffer 0 in 11 of 12 phases** (0, 8, 15, 23, 30, 1435, 1443, 1450, 1458, 733, 1099; not 366). Found by a survey of 47 menu inputs at phases 0 and 1435, then the best ones at the others (`scripts/cs_headsweep.py`, `scripts/cs_headshow.py`).
3. **Idle polls while Mario stands at the elevator steer the list end.** From poll 2188 he stands still. 1 to 24 idle polls there leave his later path and the camera exactly the same (`runs/cs/wait_2188.log`), but move the music against the glitch. The list end swings with the music, with a period of about 5 polls: delays near 4, 9, 13 and 18 give the short lists. That reached 0x1D1C18, the end S-12 could not reach.
4. **At 0x1D1C18 the picture group ef9bb79a writes the fast flags 2021fff0** (39 stars, upstairs door, both keys, moat drained) with nearly any sound unit state, as S-12 predicted offline.
5. **The delay also changes the picture a little.** At first three hits predicted for all six phases froze because the picture was not the expected one. `scripts/cs_steer3.py` now draws the real picture for each case before it searches.

## Timing

| File | Setting | Last input | Grand Star | Credits |
|---|---|---|---|---|
| Published US 1 Key movie, no headset menu (`runs/cs/full/us1key.cm_0.txt`) | cm 0 | 15860 | 15866 | 17348 |
| run 1 | cm 0 | 11596 | 11602 | 13084 |
| run 2 | cm 0 | 11048 | 11054 | 12536 |
| **run 3** | cm 0 | **11030** | **11036** | 12518 |
| run 5 | cm 0 | 11030 | 11036 | 12518 |
| run 4 | cm 60 | 11030 | 11036 | 12518 |
| run 6 | con28 / con12 | 11030 / 11028 | 11036 / 11034 | 12518 / 12516 |

Run 3 is 4830 VI (about 80 s) before the published US movie in the same model, one play of that movie. This is not a comparison with the JP TAS (4:18.983), which uses another ROM and another timing method.

## Settings

`cm n` = model of S-16 with a phase shift of n Count (a stereo frame is 1465.5). `cm 0` is the best guess for a cold power-on. The phases 8 to 30 and 1435 to 1458 are its measuring error. "+PI 1" and "+SP 1" add one clock per cartridge or sound unit DMA (knobs 1 and 2 of `cm_play.py`), as a test of small timing errors.
"Credits" = played from power-on to the credits. "Flags" = played from power-on to VI 5400 only, flags written and game alive in Castle Grounds.
All plays use `scripts/cm_play.py`, which blocks memory writes, save states and hooks. One play per cell unless noted. Logs `runs/cs/full/`.

| Setting | Run 1 | Run 2 | Run 3 | Run 4 | Run 5 | Run 6 |
|---|---|---|---|---|---|---|
| cm 0 | **credits** | **credits** | **credits** |  | **credits** | no write |
| cm 8 |  |  | **credits** |  |  |  |
| cm 15 | flags | flags | **credits** |  |  |  |
| cm 23 |  |  | **credits** |  |  |  |
| cm 30 | **credits** | flags | **credits** | flags | flags |  |
| cm 60 |  |  | no write | **credits** |  |  |
| cm 100 | no write |  | no write | no write | flags |  |
| cm 200 | no write |  | no write | flags |  |  |
| cm 300 |  |  | no write | no write | no write |  |
| cm 366 | **credits** |  | stops | no write | **credits** |  |
| cm 450 |  |  | flags | no write | no write |  |
| cm 550 |  |  | no write | flags |  |  |
| cm 650 |  |  | no write | stops | flags |  |
| cm 733 | **credits** |  | **credits** | no write | flags | flags |
| cm 850 |  |  | flags | flags | flags |  |
| cm 950 |  |  | flags | no write | no write |  |
| cm 1099 | **credits** | **credits** | **credits** | flags | flags |  |
| cm 1200 |  |  | flags | flags | no write |  |
| cm 1300 |  |  | flags | flags | no write |  |
| cm 1400 |  |  | flags |  |  |  |
| cm 1435 | stops |  | **credits** |  | no write |  |
| cm 1443 |  |  | **credits** |  |  |  |
| cm 1450 | flags |  | **credits** |  |  |  |
| cm 1458 |  |  | **credits** |  |  |  |
| cm 0, knobs 1:1 | flags | no write | no write | **credits** | no write |  |
| cm 0, knobs 1:3 2:3 |  |  | flags |  |  |  |
| cm 0, knobs 1:8 | stops |  | flags |  |  |  |
| cm 0, knobs 2:1 | flags | no write | flags |  |  |  |
| cm 0, knobs 2:3 1:3 | stops |  |  |  |  |  |
| cm 0, knobs 2:8 | flags |  | flags |  |  |  |
| cmg 0 | **credits** |  | **credits** |  |  |  |
| con28 | **credits** |  | no write | no write | no write | **credits** |
| con12 | **credits** |  | no write | no write | **credits** | **credits** |
| ii8 | **credits** |  | stops | flags |  |  |
| ii | no write |  | no write | no write |  |  |

Empty = not tested. "stops" = no write and the game stops. "knobs 1:1" = +PI 1, "2:1" = +SP 1.

**Stereo control** (same input with the menu set to stereo, same length, 22 menu polls changed, `scripts/rf_stereo.py`): runs 1 and 3 at `cm 0`, run 4 at `cm 60`, run 5 at `cm 366`, run 6 in con28. Nothing derails, flags stay 0, no Grand Star within 2500 VI after the last input. So the effect needs the headset setting, as expected. Run 2 has no control of its own.

## How the files are built

Menu head (`scripts/rf_menu.py`), idle polls at 2188, glitch input, then a stored route shifted to the new landing: rf_4's route for run 1, rf_3's for the others (`scripts/cs_join.py`, `cs_join2.py`, `cs_partner.py`). Runs 3, 4 and 5 differ only in menu polls (between 97 and 209).
The search used save states (L2). The finished files were then played from power-on without any.

## For a console test

1. Try `runs/console_run_3.json` first, from a cold power-on, with an empty save file.
2. If nothing derails or the game stops, the menus probably took one frame more or less than here. Then try `console_run_4.json`, and then `console_run_5.json`.
3. A sound clock that was already running (flash cartridge menu) changes the phase. Runs 3 to 5 together cover 23 of the 24 phases tested here (not 300), but no single file does.

## Failures

- Con28 base states made by a second power-on in one process were wrong (EEPROM already initialised, boot 80 VI shorter). Kept in `runs/cs/wrong_base/`, not used.
- One agreement test used con12 states for con28 (`runs/cs/wrong_agree/`), not used.
- First steering (seeds 1 to 4, 11, 12) ran behind head 2.6, in the wrong buffer. No result.
- Search for new pictures (`scripts/cs_draw.py`, seeds 1001 to 1003): no new picture with fast flags. Stopped when the delay idea worked.
- Runs of `cs_steer2.py` and `cs_steer3.py` up to seed 84 did **not** get their list of delays (`cs_go.ps1` passed only the first setting), so they drew delays from 0 to 60, weighted by yield. The hits are real; the logs just do not show the delays I meant to use.
- A prediction is not a hit: of the 28 predicted sounds that had been really played by 2:08 PM, 9 froze or wrote nothing in every setting played (`runs/cs/hits.*.jsonl`).
- Fast hits are not equal: run 2 works in cm 0, 15, 30 and 1099, but not with one extra clock per DMA. Run 3 is the better one.

- Steering for one fast file that works in con12, con28 and cm 0 together (seeds 81 to 94, about 25 minutes with the right delays) did not give one. Best: hit 94:0 works in con28 and in cm 0, 30, 366, 1099 and 1450 from states (L2), but not in con12.

## Limits

- **One emulator family.** Every play is headless ares v148 with the changed sound unit of S-16. That is not a second core (L5) and not a console (L6).
- The even or odd frame count of the menus is still the weak point. It depends on boot timing that S-16 does not call console exact. With one extra clock per cartridge DMA run 3 loses the write and run 4 gets it.
- The hit was chosen because it works in these settings. The phases inside the measuring error are neighbours, not nine independent tests.
- 8 MB (Expansion Pak) was not tested. The glitch writes 32 bytes at 0x5B6318, which only exists with 8 MB.
- The `skeptic` agent has not reviewed this.

## Next

1. Skeptic review of runs 1, 3, 4, 5 and 6.
2. Console test in the order above.
3. Video with the controller overlay for run 3.
4. Put the faster exit of S-07 under this hit. It needs new pictures.
