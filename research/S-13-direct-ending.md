---
id: S-13
title: Other ways to the ending, now that Bowser is optional
level: L2 (forced writes from save states) and L1 (offline models). No input file of its own so far
version: us
status: open, no input file. Reviewed by a skeptic (2026-12-26) - the mute-and-select write (point 1) is upheld at L2 and also works in the better sound model `cm` of S-16. Nothing makes that write by input yet
time_saved_estimate: 96 VI in rr if the S-07 exit is used (menu usable at 5088 instead of 5184), more without the menu. Forced only
---
# S-13 A direct way to the ending

2026-12-26. US ROM only (sha1 9bef1128...). VI = video frame from power-on, about 60 per second. Poll = controller read, 30 per second. Time of a run = VI of the last input.
Scripts `scripts/de_*`, data `runs/de/`. ii8 = both interpreters with sound lengths in steps of 8 (`external/n64headless_xr`, knob a=2). It was called our best model of a console here; S-15 and S-16 show that its sound is wrong, see the review.

## Claim
Besides the debug byte 0x8032D58C (S-10, S-11) there is another place in memory where real junk from the derailed sound task leads to the ending, or the exit to the ending can come sooner than VI 5190.
**Disproved if** no other target comes within a factor of 10 of the odds of the debug byte, and no exit is sooner than now.
**Budget** 4 hours from 8:50 AM, 3 emulators (8 when the other tracks are done).

## Prior art
S-10 (target table, 11,886 + 8,702 forced blocks), N-01, H-0003, H-0006, S-11 (stage select by input in rr, all 774 plays stop in ii8), S-07 (fast exit).
S-10's sweeps judged by the level NUMBER. The way of point 2 leaves that number at 18, so they could not see it.

## 1. One write that opens the stage select AND keeps the game alive in ii8 (new)
- In ii8 every S-11 play that sets the debug byte stops, because the third derailed audio task never ends.
- 16 bytes in front of the debug byte sits `sAudioEnabled` (0x8032D57C, `main.c:51`). When it is 0, `handle_vblank` and `handle_sp_complete` start no more audio tasks (`main.c:248`, `:292`). The later derailed tasks then never run. The game goes on without sound.
- A 32-byte write that starts at 0x32D578 covers `sNextDisplaySPTask`, `sAudioEnabled`, `gNumVblanks`, `gResetTimer`, the debug byte and the profiler byte. It does not reach `gShowDebugText`. It fits when byte 4 (audio) is 0, byte 12 (reset timer) is 0 and byte 20 (debug) is not 0.
- **Cache:** the real write comes when the first derailed task ends. In both plays traced, the lines 0x32D570 and 0x32D580 are clean then (`de_when.py`). Written one video interrupt later, the line is dirty and nothing happens (`de_mute8.py`, `de_mute10.py`).
- **Test** (`de_mute11.py`): two S-11 plays (21930134, 3e4f4f0b) that normally stop. Right after their own junk write that write is taken back and a real block from `runs/bs/pool.json` is stored instead.

| Block | Stage select and alive |
|---|---|
| start 0x32D578, fits | **110 of 110** |
| start 0x32D570, fits (also hits `sCurrentDisplaySPTask`) | 10 of 38, 24 crash, 4 stop |
| start 0x32D588, debug byte only, as in S-11 | 0 of 38 |
| the play as it is / own write taken back | 0 of 2 / 0 of 2 |

- The numbers are not independent: two plays with the same movement, watched to 14 VI after the select opened.
- **The whole chain, forced block, ii8** (`de_theend.py`): select at VI 5187, the four polls of input of `stagesel_direct_1` from poll 2389 on, "The End" starts at VI 5241, level 25, the game still runs 360 VI later. 8 of 8 (1 block in play 21930134, 7 in 3e4f4f0b). Picture: `runs/de/theend.3e4f4f0b.0.0.png`. The coloured bar in it is the profiler, set by the same write. There is no sound.
- **Price:** 3,564 of 998,719 different real blocks fit at 0x32D578 (0.36 %), 4,492 at 0x32D570 (0.45 %). Counted by event it is 1.7 %: the zeros come from black pixels.

### Search for this write by input (no hit yet)
Offline model of the RSP on real pictures, method of S-11's `ss_guide.py` (camera places that real C presses reach). Nothing here is played yet.
- `de_seeds.py`: S-11's 282,420 stored pictures against 97 + 352 pairs of sound state and list end (about 126 M evaluations). 942 writes in 0x310000-0x34B000 carry fitting data, a few within 0x100 of the address, none on it.
- Walking only those (`de_guide2.py`): the address hardly moves, no hit.
- Walking address and data together (`de_guide3.py`) works better, but it repeats itself: a process saw 37 to 55 different data rows at the address in the first 3 minutes and only about 100 after 12 minutes.
- **Total of `de_guide3.py`:** 57 runs with about 10 changed settings, about 20 process-hours, 748,782 pictures, 257 M evaluations, 8,407 writes at the exact address. Over all guides these are 315 different data rows. **0 fit.** The audio byte was never 0, the reset byte was 0 in 2 of them.
- At 0.36 to 0.45 % per random row one would expect about 1 fit in 315 rows, so 0 is no proof against the idea. But the rows are relatives of each other, not random.
- Closest so far: at the exact address 0x32D578 with audio byte 8 and reset byte 8 (list end 0x1D21F0). Two pixels one brightness step darker would do. It was not reached.
- Closest with fully fitting data: list end 0x1D21F0, layout 0x32D570, 0x38 away. List end 0x1D2228, layout 0x32D578, 0xA0 away, and its addresses move in steps of 0x20.

## 2. "The End" without the stage select (new)
- When Mario leaves VCUtM, the main level script (`levels/scripts.c`, segment 0x15, RAM 0x7E200) comes back at +0x1E0. It loops until the register is below 0, then compares with -1. -1 goes to `script_L2` at +0x238, and that runs `levels/ending`, the "The End" cake.
- Two sorts of junk get there: `eval_script_op` (0x8037E1A0-0x8037E2C4) says yes to both questions, or the script bytes at +0x1B0..+0x1EF are changed so that the walk ends in `script_L2`.
- No menu and no further press is needed. The last input would be the one before the exit.
- Offline models (`de_eval.py`, `de_scr.py`), checked in the emulator (`de_evchk.py`, forced before the exit): 70 of 100 good code blocks and 99 of 100 good script blocks start the cake and it keeps running for 400 VI.

| Target, real blocks | Length | Share of good blocks, summed over all start addresses |
|---|---|---|
| `eval_script_op` | 8 | 0.6 % (36, with 6,000 blocks per address) |
| `eval_script_op` | 32 | 0.5 % (100, with 20,000 per address) |
| level script +0x1B0..0x1EF | 32 | 0.74 % (7,369, with 998,719 per address) |
| debug byte, start 0x32D588, normal exit | 32 | 96 % |

- Blind emulator sweep (`de_sweep.py` a32, 16,640 forced blocks over 1,664 places of the script engine and scripts): 1 ending, 2 times Big Boo's Haunt, no stage select. This fits the models.
- Sweep b32 (14,556 blocks over `level_update`, `area` and the data around them): no ending, 6 stage selects: 5 by the debug byte, 1 by the test at 0x24AF20.
- It does not mute the audio, so in ii8 the later audio tasks still stop the game. Point 1 is the better target.

## 3. The fast exit of S-07 fits both targets
`de_s07.py`, list `runs/s07/exit_best.json`, rr, derail at VI 4994, bytes forced at VI 4997. L2.
| Forced | Result |
|---|---|
| nothing | Castle Grounds at VI 5038 |
| debug byte alone | stage select script starts at 5038 (now 5134), **menu usable at VI 5088** (now 5184), last input 5096 (now 5192), "The End" script at 5141 (now 5237) |
| debug byte and text byte 0x32D598 | crash at 4998, Mario has no floor there |
| `eval_script_op` returns 1 | **"The End" starts at VI 5038** |
| 8 real blocks over `eval_script_op` | 6 "The End" at 5038, 2 crash |
| 8 real blocks over the level script | 8 "The End" at 5036 or 5038 |

- Both exits were timed with the same script (`de_s07sel.py`; "now" is `stagesel_direct_1.json`, nothing forced): the gain is 96 VI, about 1.6 s. S-11 gives 5190 for the last input of that file, I count 2 VI more.
- "The End" without the menu starts 199 VI earlier than now, and needs no input after the exit.
- The write of point 1 leaves the text byte alone, so it fits this exit as well.
- With the CPU interpreted (vk DLL, old sound lengths) the exit still works (`de_fault.py`, Castle Grounds at 5038).
- **In ii8 this exit is bad** (`de_rate8.py`, input only from a shared state, 86 plays): 50 derail, 2 of them exit and live. 36 hang in the first task without a big DMA. With a fitting block of point 1 forced at the end of the first task (`de_s07m.py`) 0 of 15 derailed plays lived; 8 crashed on the CPU, and 7 did not take the audio byte.

## 4. Pause and Exit Course
`de_pause.py`, rr state of `stagesel_direct_1` before the derail, debug byte forced. Mario must stand on a floor (action flag 1 << 27). Best: select 126 VI after he stands. In `stagesel_direct_1` he is in the air at the derail, so this does not fit as it is. Worse than point 3.

## 5. The debug byte in a play that survives (ii8)
`de_ii8.py`, list 1e8b4019 (derails and survives in ii8), random real 32-byte blocks written to RDRAM one VI after the first derailed task starts.
| Start | Stage select | Other |
|---|---|---|
| 0x32D588 | 73 of 75 | 2 castle |
| 0x32D580 | 1 of 75 | 71 stop, 3 castle |
| 0x32D578 | 2 of 75 | 73 stop |
| 0x32D570 | 3 of 75 | 71 stop, 1 crash |

## Dead ideas (source, L1, unless said)
- Junk in `sCurrPlayMode`: 15 of 15 stop (L2). Level register, stack pointers, `gCurrLevelNum`, `gCurrCreditsEntry`, `gCurrDemoInput`: need an exact value or crash.
- `sWarpDest`: exact byte in a window of one frame. `sDelayedWarpOp` = credits end: about 16 bits. Warp nodes in the heap: about 15 bits.
- Title screen `100 + gDebugLevelSelect`: needs a reset, which reloads the data. `gMenuOptSelectIndex` is overwritten every frame.

## Conclusion
- **No new input file. The time to beat stays VI 5190** (`runs/stagesel_direct_1.json`, S-11, works in rr only).
- Measured against the disproof condition: no other target comes within a factor of 10 of the debug byte in raw odds. The write of point 1 is about 270 times rarer by different block (0.36 % against 96 %), about 56 times by event (1.7 %). The two ways of point 2 are more than 100 times rarer. That half of the claim is disproved.
- The raw odds are not the whole price: in ii8 the debug byte alone never lived in the plays that set it (0 of 774 in S-11, 0 of 38 here), the write of point 1 did (110 of 110, forced).
- A sooner exit exists (S-07, 96 VI), but only in rr and only with a forced byte. In ii8 it lived in 2 of 86 plays, without any useful write.

## Failures and corrections
- `de_mute8.py`, `de_mute9.py`, `de_mute10.py` came before `de_mute11.py`. Versions 8 and 10 wrote too late, when the cache line was dirty, and showed nothing. The 110 of 110 belong to version 11 only.
- `de_theend.py` first pressed when the menu script had started (VI 5137), too early. It must wait for file number 4.
- `de_eval.py` first used a wrong argument for the second call. Fixed before the counts above.
- First gain for the S-07 exit was given as 146 VI. It compared two different moments. The right number is 96 VI.
- `de_guide.py`, `de_guide2.py`: no place at the address. `de_steer.py` never had a place to play, so it is untested on a real one.
- From about 11:39 to 12:42 ten guides ran, not the allowed eight: two old ones (seeds 365, 366) had been left on.

## Not proven
- No play by input makes the write of point 1. All of point 1 is L2: forced blocks in two S-11 plays with the same movement.
- ii8 is a model of the console, not a console. The state of the cache at the write was read in that model (2 plays).
- Points 2, 3 and 4 were tested in rr or with old sound lengths, not in ii8.
- S-10's sweeps judged by level number and could not see point 2. Only the places of a32 and b32 were judged again here.

## Next experiment
1. Look for more list ends whose dark pixels land in audio and reset byte. The row (8, 8) at list end 0x1D21F0 hangs on two pixels: work out which screen pixels feed bytes 4 and 12, and choose the camera so that they lie in black, instead of a random walk.
2. As soon as one place fits: `de_steer.py`, then `ss_check.py ... set=ii8` from power-on, twice.
3. Only then combine it with a faster exit that lives in ii8.

## Files
`scripts/de_sweep.py`, `de_eval.py`, `de_scr.py`, `de_evchk.py` (point 2); `de_when.py`, `de_mute11.py`, `de_theend.py`, `de_seeds.py`, `de_mkguide3.py` -> `de_guide3.py`, `de_steer.py` (point 1); `de_s07.py`, `de_s07sel.py`, `de_fault.py`, `de_rate8.py`, `de_s07m.py` (point 3); `de_pause.py`, `de_ii8.py`.
Data in `runs/de/`: `near578.*.jsonl` (rows at the address), `dpool.*.json` (places), `guide3.*.log`, `rate8.jsonl`, `s07m.jsonl`, `seeds578.*.jsonl`, `theend.*.png`.

## Review (skeptic, 2026-12-26, 12:50 to 2 PM)
Own scripts `verify/dz_mute.py`, `dz_recount13.py`, `dz_shape.py`. Logs `runs/dz_review/mute_xr.jsonl`, `mute_cm.jsonl`, summary with `verify/dz_sum.py`. All of this is forced (L2).

**Verdict: point 1 stands and is stronger than written. The rest of the page stands as worded, partly unchecked. There is still no run.**

### The forced write, repeated
Each play starts from power-on in its own core. My own state is taken 2 VI before the derail. One real block is stored at the first CPU call after the derailed task's own junk write, or at the end of that task if it wrote nothing.
Watched 300 VI after the menu opened (the page: 14). "Selects and lives" / tries:

| What is forced | ii8, 3 plays | `cm` (S-16), 8 plays |
|---|---|---|
| fitting block at 0x32D578 | **27 of 27** | **55 of 55** |
| the same block with the audio byte set to 1 | 0 of 10 | 0 of 16 |
| real block at 0x32D588, debug byte only | 0 of 10 | 0 of 16 |
| random real block at 0x32D578 | 0 of 10 | 0 of 16 |
| nothing / own write taken back | 0 of 3 / 0 of 3 | 0 of 8 / 0 of 8 |

- **New: it does not depend on ii8.** `cm` is the model built from console measurements. It worked there at the phases 0, 15, 30, 366, 733, 1099 and 1435, with six pictures and in both sound buffers (list ends 0x1D2xxx and 0x1D5xxx).
- The row with audio byte 1 shows that switching the sound off is what saves the game.
- **The way to the end** by the presses of `stagesel_direct_1`: 20 of 20 (4 in ii8, 16 in `cm`). Level 25 at VI 5195 to 5197, still running 630 VI after the last press, sound off. Picture `runs/dz_review/pic/chain_cm_3e4f4f0b_0_1.png` shows "The End".
- In `cm` most plays write somewhere else, so the forced block stands in for a write that these plays do not make. This shows what the write would do, not how often it comes.

### Corrections
- **110 of 110 is 55 different blocks**, each used in both plays: the two processes had the same seed. My tests add 11 plays (9 different input lists, six pictures), but the movement before the glitch is nearly the same in all of them.
- **ii8 is not the best model.** S-15 was on disk at 10:35 AM, before this page was finished. The guided search (point 1) used sound states and list ends of ii8. In `cm` the same input ends at other places (0x1D22A8 instead of 0x1D22E8 for 21930134). **A place found with the ii8 states would have to be searched again in `cm`. Do that first, before more guide hours.**
- `de_theend.py`: only the log with 7 of the 8 tests is on disk. My 20 of 20 replace it.

### Odds
- 3,564 fitting blocks of 998,719 at 0x32D578: recounted with my own rule, same set.
- The rows that really landed on the address have a special shape (third word 0000000d, 00000005 and a few more). For pool blocks of that shape the share is 0.19 % at 0x32D578 and 0.49 % at 0x32D570. So about 1 fit in 315 rows is fair, and 0 found says little.
- Rows recounted: 201 + 114 = 315, audio byte 0 in none, reset byte 0 in 2. Holds.
- `rate8.jsonl` (86 plays, 50 derail, 2 exit and live) and `s07m.jsonl` (15 derailed plays with a block, 0 live, 8 crash) hold.

### Not checked
Points 2, 3 and 4 ("The End" without the menu, 96 VI from the S-07 exit, pause exit), the sweeps, and the count of 257 M evaluations. They are forced or offline and were tested by the author in rr only.
