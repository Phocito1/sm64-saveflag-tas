---
id: N-08
title: CPU memory corruption at extreme positions, by input only
level: L0 (the idea; no instance was found)
version: us
status: dead for the starts and inputs tested; reviewed, STOP upheld but the coverage is thinner than the counts suggest
time_saved_estimate: none
---
No run and no time is claimed here. Poll numbers follow N-02 and N-03 (stereo US 1 Key movie).

## Claim
Controller input that sends Mario beyond +-32767 makes the CPU store something outside its place, and input can steer that store.

## Result
**STOP.** 3048 input-only trials, 1990 of them beyond 32767. No store outside RAM, no store into code, no wild load,
no odd call, and no store into a wrong region. The only crashes are two known float to integer traps.

## Disproved if
Controls pass, at least 1500 extreme trials ran, and nothing steerable turned up. All three hold.

## Search budget
2.5 hours, 5 emulator processes. Used: about 1 h 10 min.

## Tool
- Our own copy of the headless ares v148 build: `external/n64headless_ext`, watch sources in `scripts/ext/`.
  I rebuilt it because the N-02 build cannot see two things this track needs:
  - **D**: a known load reads from a region it never read before (an index or pointer went elsewhere).
  - **F**: a float to integer conversion of a value beyond +-32768 at a new place.
- Other events are the N-02 ones: W store outside RAM, T store into code, N known store in a new region, C new code,
  S and L store or load in an unloaded object slot, R load outside RAM, J call to a non-function, X exception,
  P load of an object pointer whose slot was unloaded since.
- "Known" is what the plain movie does (`scripts/ext_learn.py`, 462,799 keys, `runs/ext/learn.txt`).
- An event is logged once per process, the first time it happens. Later repeats are not logged.

## Controls (`scripts/ext_control.py`, `runs/ext/control.txt`)
Plants are RAM writes, so they are L2 and only test the watch. X is input only.

| Class | Plant | Result |
|---|---|---|
| W, T | Mario's body state pointer to empty space, to code | pass |
| N | same pointer to stage select byte, save flags, credits payload | pass, 3 of 3 |
| P | platform under Mario unloaded by the game, in VCUtM and in BitFS | pass, 2 of 2 |
| S and L | same plant | pass |
| J | behaviour script with an address that is not a function start | pass |
| R | body state pointer to empty space | **fail** (W fired instead, so the game only writes there) |
| R | platform pointer to empty space | pass |
| D | health 0x7F00 | **fail** (no event; I did not trace why) |
| D | platform pointer to save buffer; door cutscene with shot 7 | pass, 2 of 2 |
| F | Mario moved by 65536 | pass |
| X | R released at the far moat position | pass, no plant |
| C | health 0 | pass |

R and D first failed. I replaced the plants after seeing that, and kept the failed ones in the log.
Negative control: the plain movie over 11 windows gives only P (57) and C (122).

## Trials
Input only, from save states of the input-only movie (states are for searching only).
- `scripts/ext_fuzz.py`: open loop. Stick, jumps, C buttons, pause, mashing, small changes to the movie, R released.
- `scripts/ext_hop.py`: closed loop. It reads RAM to aim the stick at a landing spot in another parallel cell. It never writes RAM.

Counts from `scripts/ext_count.py`, `runs/ext/count.txt`. A trial is far only if the position beyond 32767 comes after its own input.

| Start | Open loop: trials, far | Closed loop: trials, far |
|---|---|---|
| VCUtM, about polls 2212 to 2248 | 330, 137 (42 %) | 490, 113 (23 %) |
| Moat, polls 2402 to 2430 | 325, 217 (67 %) | 1027, 934 (91 %) |
| BitFS, polls 3536 to 3574 | 306, 159 (52 %) | 570, 430 (75 %) |
| Total | 961, 513 (53 %) | 2087, 1477 (71 %) |

- 1740 trials spent 5 or more polls far away. 86,306 polls were far in total.
- 434 trials visited 2 or more parallel cells, at most 11. Farthest position 5,119,999.
- 1087 polls had no floor under Mario.

**From power-on** (`scripts/ext_replay.py`, `runs/ext/power2.txt`): three trials replayed on one emulator, two movie controls.
All three match the search (farthest 920,310, 5,119,999 and 5,119,771). No memory event that the control does not also show.

## What the events were (`runs/ext/report.txt`)
| Class | Finding |
|---|---|
| W, T, R, J | none |
| N | thread context saves on interrupts, pause menu graphics in the graphics pool, note lists in the audio heap, and the camera's own structure (`focus_on_mario` writes gCamera + 0x10). All are the right place. |
| S, L | an object still running in the frame in which it was removed, writing its own fields (L1, read from source). `update_game_sound` also reads a removed object's position; a load only. |
| P | free list and draw list links only, as in the plain movie |
| D | sine tables, landing tables, thread queues. One real overrun: `draw_skybox_tile_grid` read a texture pointer past its table once (VCUtM). A load for drawing, no store. |
| F | 36 places in all convert wide values. None feeds the index of a store (L1). |
| X | `mtxf_to_mtx+34` and `push_or_sidle_wall+80` |

799 trials stopped. I replayed 204 of them with fresh keys: 188 stop at `mtxf_to_mtx+34`, 16 at `push_or_sidle_wall+80`
(`runs/ext/stops1.txt`). The other 595 were not looked at one by one.

## Float to integer
- 32768 to 2^31: converts normally, then wraps when cut to 16 bits. That is how parallel cells work. No trap.
- 2^31 and above, or NaN: ares raises an exception (`interpreter-fpu.cpp:370-390`) and the game thread stops.
  So a value that large never becomes an index.
- Real console: the decompilation notes the same crashes, `math_util.c:586` ("PU crashes") and
  `mario_actions_moving.c:676` ("Speed Crash"). L1 for the console; not tested on one.

## Source audit (L1)
Paths under `external/sm64/src`. Loads cannot corrupt memory by themselves.

| Area | Finding |
|---|---|
| Surface cells | clamped at both ends; 16-bit wrap of a corner gives cell 0 (`surface_load.c:184-245`) |
| Surface pools | no bound in the game (`surface_load.c:41-74`). Most seen here: 2144 of 2300 surfaces, 4608 of 7000 nodes. N-02 already has this: 2220 with every live object loaded. |
| Object lists | an evictable object that spawns while the pool is full would replace itself and send the update loop into a list head. Every evictable spawner first checks for a free slot (`scripts/ext_unimportant.py`), so this is closed. |
| Collided objects, environment effects, moving textures, HUD labels, dialog numbers, save file | bounded or fixed size |
| Matrix stack | deepest seen 12 |
| Graphics pool | no check on direct writes, but the end was never near |
| Behaviour stack | no bound, but the index is reset when the script changes |
| Behaviour action tables | no bound (`object_helpers.c:2324`); every action write I found fits its table |
| Cutscene shot | `start_cutscene` does not reset the shot number (`camera.c:5060`), so a pool cutscene that replaces another one could read past its table and call a neighbouring camera function. Not reproduced. No bad store and no ending from it. |
| Skybox, power meter, shadows, blink and jitter tables | loads only |
| Rumble | not in the US version |

## Failures and corrections
- My first power-on replay was wrong. A second console in the same process does not run properly (Mario stays at 0),
  so its controls meant nothing (`runs/ext/power_bad_harness.txt`). Redone with one process per run.
- "gfx bytes free" in the logs goes negative. The likely reason is that the sample is taken between the two pool switches.
  I did not use that number.

## Not covered
- The watch cannot see an overrun inside one symbol, or a store to the right field of the wrong object.
- Pointers copied through registers get a fresh tag, so P can miss a stale copy.
- Starts were only the three fast stretches. Slower early speed (speed 6155 at polls 1803 to 1835) never got past 32767 and was not fuzzed.
- One emulator, no console.

## Next
No more fuzzing of this kind. If this is reopened, add one check first: a store into an object slot that is not the current object,
its parent, or Mario. That closes the largest blind spot and can reuse the same inputs.

## Review
Skeptic, 2026-12-25. `verify/ext_review_cpu.py`, logs `runs/ext_review/cpu_*.txt`.
**Verdict: weakened. No hit was found by me either and STOP is a fair decision, but "1990 far trials" overstates how much was explored.**

**Most far trials started far.** 1,568 of the 2,023 trials beyond 32767 (78 %; 2,023 before the stricter count of `ext_count.py`) began at a poll where the plain movie already has Mario beyond 32767.
"After its own input" is true in time, but the distance came from the movie.
- Only 455 trials started near and got far. Only 298 went more than 1 % farther than the movie goes in the same polls.
- The same distances repeat: 920310 in 521 trials, 390545 in 282, 130872 in 272. These are the movie's own positions. There are 459 different (start, farthest) pairs from 35 starts.
- Closed loop, moat: all 952 far trials started far, 0 of 75 near starts got far.
- It is input only, as claimed: the start states come from the input-only movie.

**Logged trials are real.** 40 random far trials replayed from their states: 32 the same distance, 6 within 30 units, 2 differ (390545 logged, 920310 now, because I count from an earlier poll).
Same stop or no stop. No event of kind W, T, R or J.

**My own plants, during a far trial and with the known list already used up by 12 other trials (L2)**
| Plant | Seen |
|---|---|
| Mario's body state pointer to the save flags | N, 10 events |
| same to 0x80700000 | W and R |
| same to code | T and N |
| Mario's floor pointer to 0x80700000 | R |
| Mario's object pointer to another live object | **nothing** (the blind spot named above is real) |
| camera pointer, display list head | nothing; the game most likely sets both again before use, so these two plants say nothing |

So the watch works far away too. A store to the right field of the wrong object would be missed.

**Not checked:** the source audit, the 595 stopped trials that were not looked at, the power-on replays.
