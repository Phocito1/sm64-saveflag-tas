---
id: S-19
title: Steer the junk write to the stage select by picture and sound, in the console sound model
level: L4 in the model `cm` for four full files (power-on, controller input only, unmodified ROM, one emulator core). The mute write itself stays L2 (forced)
version: us
status: open. Two useful files that together cover all 12 phases, not checked by a skeptic, no console test
time_saved_estimate: none against the older file of the same kind (it is 73 VI slower than `stagesel_direct_1`, which only works in the old `rr` setting)
---
# S-19 Steering to the stage select write

2026-12-26, 1:55 PM to about 5:45 PM. US ROM only (sha1 9bef1128...). 4 MB, empty EEPROM. Model `cm` of S-16 (changed ares, both interpreters).
**Timing method: video frames (VI) from power-on to the frame of the last controller input, about 60 per second.** Not the TASVideos or RTA method. Poll = controller read, 30 per second.
Scripts `scripts/sr_*`, data `runs/sr/`.

## Claim
The steering search that found `console_run_3` (S-17) can be aimed at the bytes around 0x8032D58C, so that a full input file opens the stage select and reaches "The End" without Bowser in `cm`.
**Disproved if** 4 hours with 8 processes give no write at the address by input, or if every play with the write stops.
**Budget** 4 hours, at most 8 emulator processes, 5 GB.

## Result
1. **Yes, but with the plain debug byte, not with the mute write.** The 32 bytes land at 0x32D588, byte 4 is not 0, the sound stays on.
2. **`runs/direct_run_31.json` reaches "The End" from power-on in 11 of the 12 phases of S-16.** It fails at 366. Last input poll 2426, VI 5263 (5261 in phase 733).
3. **`runs/direct_run_32.json` is the same run behind another menu input (head 3.36).** It also works in 11 of 12, and at 366. It fails at 1435. So runs 31 and 32 together cover all 12 phases, and 8 of the 10 other phases tried (not 500 and 600). No single file does.
   `runs/direct_run_33.json` is **S-18's** `direct_run_10.json` behind head 3.36: 10 of 12, good at 366, and 32 VI faster. With `direct_run_10` (11 of 12 by S-18's own plays, not 366) it covers all 12 too. The hit is S-18's, only the menu input is from here.
4. The mute write (0x32D578 with bytes 4 and 12 = 0, byte 20 not 0) was **not** reached by input, not even offline.

These 11 phases are neighbours that lead to the same list end and the same write. They are not 11 independent tests.

## Runs
Played by `scripts/cm_play.py` through `scripts/sr_full.py`: one fresh process per phase, from power-on, memory writes, states and hooks blocked, watched 2,500 VI after the last input.
"Yes" = level 25 reached, still level 25 at the end, sound thread and game not stopped. Logs `runs/sr/full/`.

| File | Derail VI | Debug byte | Menu open (cm 0) | Last input | 12 phases of S-16 |
|---|---|---|---|---|---|
| `runs/direct_run_30.json` | 5009 | 0x19 | 5221 | poll 2408, VI 5227 | 3 of 12 (0, 8, 15) |
| **`runs/direct_run_31.json`** | 5045 | 0xC9 | 5257 | poll 2426, VI 5263 | **11 of 12** (not 366) |
| `runs/direct_run_32.json` | 5045 | 0xC9 | 5257 | poll 2426, VI 5263 (5261 in phase 1443) | **11 of 12** (not 1435) |
| `runs/direct_run_33.json` | 5009 | 0xF3 | not measured | poll 2410, VI 5231 (5229 in phase 1443) | 10 of 12 (not 733, 1435) |

Phases outside the measuring error of S-16 (a frame is 1465.5 Count):

| Phase | 100 | 200 | 300 | 430 | 500 | 600 | 800 | 900 | 1200 | 1300 |
|---|---|---|---|---|---|---|---|---|---|---|
| Run 31 | no | yes | no | no | no | no | yes | yes | yes | yes |
| Run 32 | yes | yes | yes | yes | no | no | yes | no | no | no |

- Run 31 at `cmg 0` (guessed RSP words): yes.
- Run 31 a second time at `cm 0` (`runs/sr/run31_repeat.json`, same input): yes, so 2 of 2 plays.
- **Stereo control** (`runs/sr/run31_stereo.json`, same length, headset not chosen, `scripts/rf_stereo.py`): nothing is written, no level 25. 0 of 1 (cm 0).
- No stereo control for run 32 or 33.
- Pictures of run 31 at cm 0: `runs/sr/pic/run31_5240.png` (stage select), `run31_5500.png` (the cake and "The End"). The coloured bar and the MEM / BUF numbers are the profiler and debug text, switched on by other bytes of the same write.
- Compared with S-18's `runs/direct_run_10.json` (last input VI 5231, also 11 of 12 without 366): that file is 32 VI faster. Runs 31 and 32 use another picture, another list end and another delay, so they are a second way to the same result. Only the files behind head 3.36 (32 and 33) are known to work at 366.
- S-11's `stagesel_direct_1.json` has its last input at VI 5190, but only works in `rr`.

## How it works
1. **Movement and menu** of `console_run_3`: head 1.14, movement kind `-4_2236_8_5960_-3410000.0`.
2. **Camera place** (C-left and C-right presses, then R held from poll r0 2227) decides the picture, and with it the address. The offline model gives a write at 0x32D588 at list end 0x1D2100 with all 30 sound states tested (place 4efa3f6f, drawn as picture 9c5fe003 in the real play).
3. **Idle polls at poll 2188** move the music. Runs 31 and 32 use 21. Only multiples of 3 can work here: with others another framebuffer is read (0 pictures could hit).
4. **C-down at tail polls 54 and 57** picks the exact list end.
5. **Menu**: the four polls of `runs/library/stagesel_direct_1.json`. The first of them may come at poll 2422 to 2425 (cm 0).

## Forced test first (L2, research only)
`scripts/sr_force.py`, plays of `runs/cs/hits.*` that live by themselves, cm 0, real junk blocks forced at the end of the first task (`runs/sr/force.1.log`):

| Forced | Select opens and game lives |
|---|---|
| debug byte block at 0x32D588 | 5 of 6 |
| fitting mute block at 0x32D578 | 6 of 6 |

S-13's review had 0 of 16 for the debug byte. Behind this movement the later tasks usually end by themselves, so the mute is not needed.

## How often does the game live with the debug byte?
Counted by `scripts/sr_count.py` from `runs/sr/hits.*.jsonl`. All are input only from states (L2 for the search).

| Picture | List end | Delay | Inputs that wrote the byte | Lived in cm 0 | Best phase count |
|---|---|---|---|---|---|
| **9c5fe003** | 0x1D2100 | 21 | 10 | 6 | **11** (4 inputs; 2 more had 10) |
| 64cf9506 | 0x1D2100 | 21 | 20 | 0 | 0 |
| 6afff68b | 0x1D2100 | 12 | 14 | 2 | 2 |
| 6afff68b | 0x1D2100 | 60 | 1 | 1 | 3 |
| fea92257 | 0x1D2100 | 27 | 4 | 0 | 0 |
| fac10a78 | 0x1D2138 | 45 | 5 | 5 | 3 |
| fac10a78 | 0x1D2138 | 27 | 4 | 0 | 0 |
| 9ec15c09 | 0x1D2138 | 3 | 3 | 2 | 3 |
| 9ec15c09 | 0x1D2138 | 12 | 12 | 0 | 0 |
| 7f7863b3 | 0x1D2138 | 60 | 1 | 0 | 0 |
| **All** | | | **74** | **16 (22 %)** | |

- **S-11's 0 of 774 does not carry over to `cm`.** But 74 inputs are only 10 groups of relatives. By group, 5 of 10 had a live play.
- The rest stop because a later derailed task does not end. Which list that task uses is fixed before tail poll ln-7.
- Two separate things are needed: the later tasks must end, and the list end must be the same in all phases. Most hits have only one of them. Of 30 hits measured in all 12 phases, 26 had the same end in 2 or 3 of them, 2 in 9 and 2 in 11 (`runs/sr/rstab.jsonl`).

## Search
| Step | Script | Amount |
|---|---|---|
| Stored cs, rf, ss and de pictures against 839 pairs of state and list end from `cm` | `sr_seeds.py` | 4,962 pictures, 4.16 M evaluations, 1,414 writes near the target, 0 at the address, 0 with mute data |
| Camera search from those seeds | `sr_guide.py`, 49 starts | at least 680,604 pictures, 93 M evaluations, 161 camera places with 8 pictures, all for the debug byte, only at ends 0x1D2100 and 0x1D2138 |
| Steering with real input | `sr_steer.py` | 458 cases, 13,989 sounds, 86 plays (74 different), 74 of 74 wrote the byte as predicted |
| Partner menu input for phase 366 | `sr_partner.py` | 2 heads tried, the second one worked |

- The camera arithmetic in `sr_cam.py` (C-left and C-right only) matched the emulator in 270 of 270 places. It made the search about 20 times faster.
- Mute data: at least 1,957 fitting writes were seen in the guides, none within 0x80 of the address.

## Failures
- **Seeds:** no stored picture hits in `cm`.
- **Repairing hits** (`sr_repair.py`): other presses from ln-7 to 9 polls after ln. 83 plays, 0 live. The second task's list did not react to them.
- **C-down while R already holds the camera** (delay list `cd`): in nearly all cases the derail came too early.
- **Delays not divisible by 3:** wasted most of the early steering time.
- **Short delays** (0 to 18, seeds 181 and 182, 1,958 sounds) to save up to 42 VI: best 2 of 12.
- **Phase 366 with head 1.14:** the list lies in the second buffer (0x1D5300). None of the 8 pictures hits there (`sr_both.py`).
- **Head 1.22** as partner at 366: second buffer too.
- Early guides kept repeating the same places. Penalties and a bank of 300,000 press patterns (`sr_bank.py`) helped a little. No place at any other list end was found.
- The phase stability survey (`sr_stab.py`) was stopped after 9 sounds, too slow.
- **Process limit broken:** while the first full file was checked (2:48 to 3:04 PM), 9 to 10 of my emulator processes ran, over the 8 allowed.
- **Memory limit broken:** from about 2:57 to 3:20 PM my processes used about 6 GB together, over the 5 GB allowed. Then reduced to about 4 GB.

## Not proven
- **One core.** `cm` is a changed ares with a sound unit built from measurements. No second core (L5), no console (L6).
- The working phases outside the measuring error have gaps (100, 300, 430, 500, 600 for run 31), so a console that differs more from `cm` than S-16 estimates can miss.
- Why some later tasks end and others do not.
- The offline model stopped after 30,000 RSP instructions. S-18 found that this hides about two thirds of the useful writes, so "0 mute writes" and "8 pictures" are too low as statements about the game.
- The Expansion Pak was not tested.

## Next
1. Skeptic review of runs 31, 32 and 33, then a console test: `direct_run_10` or run 31 first, and the partner with head 3.36 (33 or 32) when nothing happens. Phase 366 stands for a sound clock that was already running, as after a flash cartridge menu.
2. A partner for phases 500 and 600.
3. Repeat `sr_guide.py` with a limit of 120,000 instructions.

## Files
- Runs: `runs/direct_run_30.json`, `runs/direct_run_31.json`, `runs/direct_run_32.json`, `runs/direct_run_33.json` (hit from S-18).
- Search: `scripts/sr_lib.py`, `sr_seeds.py`, `sr_cam.py`, `sr_camrec.py`, `sr_bank.py`, `sr_guide.py`, `sr_bases.py`, `sr_steer.py`, `sr_partner.py`, `sr_repair.py`, `sr_both.py`, `sr_stab.py`.
- Build and check: `scripts/sr_join.py`, `sr_full.py`, `sr_shots.py`, `sr_force.py`, `sr_count.py`, `sr_sum.py`, `sr_rtry.py`.
- Process control: `scripts/sr_go.ps1`, `sr_watch.ps1`.
- Data in `runs/sr/`: `hits.*`, `cases.*`, `joint/`, `places.*`, `leads.*`, `partner.1.jsonl`, `rtry.*`, `rstab.jsonl`, `full/`, `pic/`, `log/`.
