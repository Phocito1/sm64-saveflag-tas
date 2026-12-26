---
id: S-10
title: Can one junk write skip more than the castle door? The stage select as target
level: L2 (forced writes from save states, offline model for the rates). No input file, nothing found by input alone
version: us
status: open. One target is worth hunting (debug byte). Reviewed by a skeptic (2026-12-26) - L2 stands, but it does not work with the exit of S-07 or of the published movie, only with v3's kind of exit
time_saved_estimate: about 3100 video frames (52 s) against run v3 if the stage select opens, estimate from a forced state, the fight was not played
---
# S-10 A bigger skip than the castle door

2026-12-26. US ROM only. Headless ares v148 (`external/n64headless`, and the vk build where named), 4 MB. VI = video frame from power-on (about 60/s).
Scripts `scripts/bs_*`, data `runs/bs/`. No web search. This track did not have a `skeptic` review.

## Answer
1. **Yes, one byte would skip almost everything: `gDebugLevelSelect` (0x8032D58C).** If it is not zero when Mario leaves VCUtM, the game opens its own stage select, and the controller picks Bowser 3.
   No door, stars, castle or Bowser in the Sky. Forced only (L2).
2. **Correction to N-01:** the natural 32-byte junk write does not kill the game in derailed runs. 150 of 156 forced real junk blocks opened the stage select and went on (three derailed runs).
   N-01's "8 of 8 dead" repeats in its own state (11 of 12 dead), which has no derail. I do not know why the two differ.
3. **The CPU cache is the real cost.** During the derailed tasks of v3 the stage select opened in 40 of 340 tries: 35 of 104 in the first task, 5 of 236 in the later ones.
4. **No picture we have does it.** The offline scan of 19,357 pictures has one write at the right place, and that one needs the other audio buffer than its picture was recorded with. A short search found no matching sound.
5. **Odds:** roughly 1 stage select per 40 to 90 door hits, so on the order of 700 to 1,600 emulator-hours. This rests on S-01's two hits and could be wrong by several times.
6. The same skip through the program code (0x8024AF20) is about 1,200 to 2,400 times rarer than the door, and our normal build cannot show it.
7. A second trigger later in the run: no way found (source and one speed measurement).

## Claim
A junk write by the derailed audio task over `gDebugLevelSelect`, before the warp out of VCUtM fires, opens the stage select, and controller input alone then starts Bowser 3.
**Disproved if** real junk blocks there kill the game or the CPU never sees them (neither happened, L2), or if a scan of 100,000 more pictures, each paired with its own audio buffer, has no write at 0x32D588.
**Budget** 2 hours, 3 emulators. Used about 1 h 40 min, never more than 3 emulator processes. The two `bs_push` processes hold two cores each (one runs at a time).

## Prior art
- H-0006 names `gDebugLevelSelect` as target. N-01 has tolerance and cache loss (5 of 40 survive). `payload-analysis.md`: `sWarpDest` alone hangs.
- S-01: 2 of 13 places from the model hit from power-on, about 35 emulator-hours.

## 1. Targets
Addresses from `external/sm64/build/us/sm64.us.map`. "Scan" = distinct single-row writes at a useful start, 19,357 pictures.
"Tolerance" = share of real junk blocks (`runs/bs/pool.json`, 998,719 blocks) that give progress.

| Target | Address | Tolerance on real blocks | Scan | Saves | Risk, verdict |
|---|---|---|---|---|---|
| Save flags (door), for comparison | 0x207708, 4 starts | door bit 74 to 75 % at three starts, 1.5 % at 0x207700 | 42 | already in v3 | works (L4) |
| **`gDebugLevelSelect`** (`main.c:55`, `level_update.c:826`) | 0x32D58C, start 0x32D588 | 32 bytes: 150 of 156 when the CPU sees it. With cache, first task: 35 of 104 | 1, other buffer | about 52 s | **best target** |
| same, start 0x32D580 | | 3 of 60, rest stops | not counted | same | poor |
| Test in `initiate_delayed_warp` (`level_update.c:826`) | code 0x24AF20 | 8 bytes: 38 of 300. 32 bytes: 1 of 166. 0x24AF08: 1 of 60. 0x24AF18: 0 of 60 | 4 (32 bytes), 0 (8 bytes) | about 52 s | the 4 real blocks all stop the game |
| Bowser health, last fight (`bowser.inc.c:1582, 1778`) | 0x3305F6 | 20 of 40 give 1 or less, 40 of 40 load. Starts 0x3305E8 and F0 stop the game (1 to 2 tries each) | 1 at the good starts | about 10 s | needs a second write besides the door, not worth it |
| `sWarpDest` (`level_update.c:164`) | 0x33B248 | needs exact type, level, area and node | 0 | large | rewritten at `:615-630`, dead |
| `sDelayedWarpOp`, `sSourceWarpNodeId` | 0x33B252, 0x33B256 | exact values; nodes of this level only (`:873-876`) | 0 | none alone | dead |
| `gCurrCreditsEntry` | 0x32DDD0 | must be a valid pointer, alone does nothing | | ending | dead |
| `gCurrLevelNum`, `gCurrAreaIndex` | 0x32DDF8, 0x33BACA | junk gives a level that does not exist | | none | crashes, dead |
| Mario action, position | 0x33B170 | action 0x1909 outside Bowser 3 gave no credits (N-01) | | none | dead |
| `gWarpCheckpoint` (`save_file.c:620-640`) | 0x33B4A0 | about 15 fixed bits, paintings only | | small | dead |
| Warp nodes in VCUtM, next level's objects | heap, 0x33D488 | node id, level and pointer must fit; the pool is cleared at level load | | large | dead |

A target that needs 15 or more exact bits comes on top of the rare address, so I call it dead by price (L1).

## 2. Forced tests (L2)
**Stage select, played on by controller** (`bs_b3.py`, `bs_stage.py`, pictures `stage_select.png`, `stage_600.png`):
- Stage select at VI 5221, Bowser 3 loads at VI 5296, Bowser acts normally.
- Mario has control at VI 5794 (28 of 28 debug-byte blocks) or 5879 (32 of 32 code blocks), while mashing A through the opening cutscene. The cutscene comes because the file number is 4 and that file is empty (`level_update.c:1183-1190`).
- v3 enters Bowser 3 at VI 8799 and has its Grand Star at 11024, so 2225 frames. Added to 5794 or 5879 that gives a Grand Star near VI 7900 or a little earlier. **This is an estimate. I did not play the fight after this entry.**
- ~~With S-07's exit about 130 frames more (also not tested together).~~ Wrong, see the review: the game stops there. Stage 25 on that list is the ending itself. Whether that counts as finishing the game is a matter of opinion.

**Debug byte, 32 real bytes at 0x32D588**

| Test | Result | Log |
|---|---|---|
| v3, one moment | 56 of 60 stage select, 0 stops | `tol_dbg_32.jsonl` |
| v3, 96 blocks, moments from VI 5045 to 5165 | 90 stage select, 0 stops. Of the 6 misses 5 blocks had a zero at the byte itself, 1 was written at VI 5165, probably too late | `dbgt.jsonl` |
| runs fast_3 and fast_4, 30 each | 60 of 60 | `dbgt.fast_3.jsonl`, `dbgt.fast_4.jsonl` |
| v3 before the derail, junk written while a derailed task runs (CPU interpreter) | **40 of 340** stage select, 23 stops, line dirty in 286 | `cache*.jsonl` |
| N-01's state (US 1 Key movie, no derail) | 1 of 12, 11 stops | `n01.log` |

- The first three rows write at a frame edge, where the line is seldom dirty. The fourth is the honest one. It samples only moments when the CPU calls one of 11 functions, in one run.
- "150 of 156" in the answer is the second and third row together.
- The one real write of the scan (d83da6bd6443f287ffff...) also opens it when forced (`real.data.0.jsonl`).

**Other places**
- Zeros over code that runs before the exit (4,816 trials, stopped early, `sweep.z1.*`): other levels, title screen or game over, none goes to the ending.
- Real writes of the scan, forced one by one: 7,184 trials (one of three parts unfinished) in level_update, area, level_script and save_file code (`real.code.*.prog`), no useful effect.
- 8,702 trials in data, rodata, engine and bss, one block per address (`real.data.*.prog`): only the debug byte helped. The bss part is mostly undone, the heap was not started.

## 3. Our emulator hides writes over code
SP DMA in ares writes RDRAM without telling the CPU recompiler (`external/ares-src/ares/n64/rsp/dma.cpp:61-62`; only `memory/bus.hpp:62,94` does). Old compiled code stays in use (`cpu/recompiler.cpp:808-841`).
`bs_t2.py`: a write of the DMA kind over 0x24AF20 works in 0 of 4 with the recompiler and 4 of 4 with the interpreter.
So any search for code targets in the normal build misses real hits. This is an emulator error, not the game. Data targets such as the debug byte are not affected.

## 4. A second trigger later in the run
- The far steps work in VCUtM because the floor rises, so a step out of the level still counts as landing (`mario_step.c`, `perform_air_quarter_step`).
- Bowser in the Sky's moving platforms slide, turn or tilt (`levels/bits/script.c:19-30`), Bowser 3 only has falling ones, the castle only the floor trap. I found no rising floor (L1).
- Fastest forward speed in v3 after VCUtM (`bs_speed.py`): 710 in the castle basement, 675 in Bowser in the Sky, 110 in Bowser 3. S-07's trigger needs about 51.6 million.
- I did not test inputs that try to build speed there. With the stage select a second trigger is not needed.

## 5. Rates and odds
- Scan: 94,231,240 evaluations, 4,173,982 distinct writes, 1,240 of 1,526 jobs (`scan.log`). It covers the first derailed task only.
- **Weak point of the scan:** all 20,679 stored pictures with a known list end come from the first audio buffer, but 22 % of the distinct writes pair them with a list end in the second one. All 42 door writes and the 4 code writes are in the first. The debug-byte write is not.
- `bs_push.py` on picture 1a021309: 504 sounds from two processes, none in the second buffer. Stopped by me after that finding.
- Near the debug byte (0x32D400 to 0x32D700, 96 places) the scan has 234 writes in the right buffer, 2.4 per place. At 0x32D588 itself it has 0.
- Door: 42 x 0.75 = 31.5 good writes. Debug byte: 1 (seen, wrong buffer) to 2.4 (neighbours) x 0.34 = 0.34 to 0.8. That is 1 in 40 to 1 in 90.
- S-01 needed about 17 emulator-hours per door hit, so about 700 to 1,600 here. The two S-01 hits are a very small sample.
- Code target: 4 writes x about 1 in 150 to 300 = 0.013 to 0.027, so 1 in 1,200 to 1 in 2,400 of the door.

## Failures and gaps
- No input-only hit, no full run, no stereo control (nothing to control).
- `bs_push.py` aimed at a picture that cannot match. I should have checked the audio buffer first.
- The first Bowser test hung at the start 0x3305E8; the second used only two starts.
- One run of 300 blocks at 0x24AF20 ended after 166 because the emulator crashed.
- Why N-01's state dies and the derailed runs do not is open. A run that behaves like N-01's state would lose this target.

## Experiments
| Date | Engine | Command | Seed | Result |
|---|---|---|---|---|
| 12-26 | offline model | `bs_scan.py` | fixed in script | rates above |
| 12-26 | ares, plain | `bs_tol.py 300 0x24af20 8`, `... 32`, `60 0x32d588 32` | pool order | tolerance table |
| 12-26 | ares, plain | `bs_dbgt.py 96 5045 5166`; `30 5062 5100 fast_3`, `fast_4` | 21 | 90 of 96, 60 of 60 |
| 12-26 | ares, vk, CPU interpreter | `bs_cache.py 40 330`; `150 420 9`; `150 420 10` | 8, 9, 10 | 40 of 340 |
| 12-26 | ares, plain | `bs_bowser2.py junk 40` | 3 | 20 of 40 with health 1 or less |
| 12-26 | ares, plain | `bs_b3.py` | none | control at VI 5794 or 5879 |

## Conclusion
Not a dead end, but no hit. The debug byte is the only target found that is both tolerant and skips most of the run.

## Next experiment
1. Scan only for 0x32D588, with each picture paired with sounds of its own audio buffer, and record pictures for the second buffer too. Push every place found with `bs_push.py`, and judge by the stage select opening.
2. Before that, play the fight from the forced state (`bs_b3.py`) to replace the time estimate by a measured one, and find out why N-01's state dies.

## Review (skeptic, 2026-12-26, 4 AM)
No memory was written by scripts of mine. I ran the track's own forced tests again (new log names), recounted its logs, and played the inputs read-only from power-on (`verify/xr_floor.py`). VI = video frame from power-on.

**Verdict: weakened. The L2 part stands, for one kind of exit only. The price (700 to 1,600 emulator-hours) is a guess on one write.**

| Claim | Verdict | Evidence |
|---|---|---|
| Addresses | **hold** | map file and disassembly of the built ROM: `gDebugLevelSelect` 0x8032D58C, `gShowDebugText` 0x8032D598, the test at 0x8024AF20 is `lb` of 0x8032D58C, `sWarpDest`, `sDelayedWarpOp`, `gWarpCheckpoint`, `sBowserHealth` (0x803305F4) as given |
| Real junk words | **hold** | `pool.json` holds 998,719 different 32-byte blocks from the offline scan. 96 % have a non-zero byte at the place of the debug byte. They are model output, not recorded from a real derail |
| 150 of 156 open the stage select | **holds** | logs recounted. Run again on v3: 24 of 24 (`runs/xr_review/s10_v3.txt`) |
| 40 of 340 with cache timing | **holds, with an omission** | recounted. 22 of the 23 stops are in the first task: there 35 of 104 open it and **22 of 104 stop the game**. 12 of those stops came with the junk seen by the CPU; I did not find out why |
| "I do not know why the two differ" (N-01) | **solved** | below |
| "This corrects N-01" | **only half** | N-01 is right for its own exit |
| With S-07's exit about 130 frames more | **refuted** | below |

**Why N-01's state dies.** The 32 bytes also cover `gShowDebugText`. When it is not zero, `debug_print_speed_action_normal` (`mario.c:1232-1251`) reads `m->floor->normal` every frame without a NULL check.
- In the published movie (N-01's state) Mario's floor pointer is 0 from poll 2310 to 2331, after the elevator throws him down. In S-07's exit it is 0 from poll 2304 to 2325. In v3 there is a floor below him and the pointer is never 0 from poll 2280 to 2400 (`runs/xr_review/floor_movie.txt`, `floor_exit.txt`, `floor_v3.txt`).
- N-01's test run again (`s10_n01.txt`): all 11 blocks that die have a non-zero byte at 0x32D598. The one that lives has 0 there. Of the single words, only 0x32D598 kills.
- **The derail is not the reason:** in the stereo control of v3, which has no derail, 24 of 24 blocks also open the stage select (`s10_v3st.txt`).

**What follows**
- Hunt for this target only with exits like that of v3, where Mario keeps a floor. In S-07's setup only blocks with a zero at 0x32D598 can work: 1.9 % of the pool.
- The gain cannot be added to S-07's.

**What the page leaves out**
- The scan has 25 writes of any shape over the debug byte (`bs_rate.py`), most of them of several rows from 0x32CE28 or 0x32CE30. All of S-08's and S-09's surviving hits are wide writes, so "single row only" is not a safe filter in general.
  Here the wide ones also cover `gActiveSPTask` and the other task pointers (0x32D568 to 0x32D578), so I expect them to stop the game (L1, not tested).
- `gNumVblanks` (0x32D580) is in the same cache line and is written every frame. That explains why the line is nearly always dirty.
- The stage select was watched for about 50 to 200 VI in the tolerance tests, up to VI 6500 in `b3.log`. No test covers 5000 VI.

**Not checked:** the Bowser health table, the sweeps, the speed table, the time estimate (the fight is still not played), and whether the stage select counts as a finish.
