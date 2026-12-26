---
id: S-07
title: A faster way out of the Vanish Cap level, by one very fast step
level: L4 for the derail together with the fast exit (full input file from power-on, unmodified US ROM, one emulator build). No key hit with it yet, so not a faster run
version: us
status: open, works. Reviewed by a skeptic twice (2026-12-26) - the exit stands at L4. S-08 has since put a key hit on it, but not a faster run
time_saved_estimate: 133 video frames (2.2 s) at Castle Grounds against run v3, 96 to 100 against the S-05 head, once a key hit exists with this setup
---
# S-07 A faster way out of the Vanish Cap level

2026-12-25. US ROM only. Headless ares v148, vk build, recompilers, 4 MB, empty EEPROM. VI = video frame from power-on (60 per second). Poll = controller read (30 per second), movie poll = poll - 53.
**This is not a run.** It is a new end of the glitch setup. The save flags were not hit. This track could not start the `skeptic` agent, and no web search was done.

## Answer
1. **Standing at z -6100 is not possible.** The long jump chain always ends at z -6503. And the reviewer's solutions from there would not leave the level anyway.
2. **Another way works.** Not two far steps, but one, about 62 million units long. At that distance the camera's own rounding error is enough for the bad pan, and the turning elevator throws Mario onto the exit like in the published movie.

| From power-on | Derail (first long DMA) | Castle Grounds loads | Between |
|---|---|---|---|
| Run v3 | VI 5011 | 5171 | 160 |
| S-05 head | 4976 | 5134 to 5138 | 158 to 162 |
| **S-07, `runs/s07/exit_best.json`** | **4994** | **5038** | **44** |

Mario can swim in the first frame after the load, at the same place as in v3 (VI 5068 against 5202, `ctl/trace_join.txt`, `ctl/trace_v3.txt`).

## Claim
Input alone can put the bad pan into the last frame before the elevator turns (poll 2302), so that the warp starts one game frame later.
**Disproved if** no speed the chain can reach gives both, or if the game never survives the derail there.
**Budget** 1.5 hours, 2 emulators. Used about 70 minutes.

## Prior art
S-05 (section 3 and its review) and H-0002. The exit itself is that of the published movie. I found no note in this project about the camera rounding. Not searched on the web.

## 1. Why not z -6100
- The level has a wall at z -6553, facing north (`levels/vcutm/areas/1/collision.inc.c`, triangles (0,-3276,-6553) (3738,0,-6553) (0,0,-6553) and its partner). It pushes Mario out to 50 units (`mario_step.c:268`), so to z -6503. South of it there is no floor.
- All chain ends I have, S-05's 223 and the 147 logged here, are at exactly z -6503.0.
- He stays on the spot only because each step goes to a place without floor (`mario_step.c:277`). For that the first quarter step over the edge must be longer than the way to the edge.
  Before it he made at least 5 quarter steps at two thirds of that speed, on a platform 606 units deep. So this step is at most 182 units, and he can never be stopped north of z -6371 (L1, `s07_wall.py`).
- Moving there later fails too. The chain cannot turn him, and with the final speed a step inside the home level is impossible.

**The reviewer's solutions do not exit (offline, L1).** The turn of the elevator does not only push him down, it also moves him in x by X (cos 512 - 1), about 1 unit in 830 (`platform_displacement.c:123-157`). S-05's planner left this out.
For the example (X 13.1 million) that is 15,800 units, and there is no floor there. This holds for all "exit" lines in `runs/aw_review/place.*` (`s07_throw.py`). The same formula gives the movie's real place within 3 units (2095901 against 2095904).
With the correct formula the total X must stay below about 2.36 million. I did not search two-step solutions again with it.

## 2. One step is enough
- Every frame the camera rebuilds its focus from an angle (`clamp_pitch`, `camera.c:3001`, `3974-3989`). `sins` drops the lowest 4 bits of that angle, and `atan2s` has 1024 steps.
- Mario moves along an exact multiple of 16 angle units. When `atan2s` comes out a little too low, the view is off by a full 16 units, always so that he is on the left. That is 0.00153 of the distance.
- The limit of 79,200 units is reached from 51.6 million units on. Measured: 62.16 million gives camera x -95,404 (predicted -95,404), 85.47 million gives -131,120 (predicted -131,120).
- Walking at this speed should crash (`tilt_body_walking`, forwardVel * 170 over 2^31, L1). So the step is made in the **landing** action of a long jump, which has no such code (`mario_actions_moving.c:1722-1756`). It cannot turn him, so the facing must be right from the first long jump on.

**Which facings work** (offline, up to 91 million, `s07_lattice.py`, `s07_lattice2.py`):
| Facing | Step speed | Result |
|---|---|---|
| -128 to -113 | 85,464,880 to 85,465,400 | played from a state (L2): far pan yes, but he lands on the seesaw platform, death warp instead of the exit |
| -160 to -145, -192 to -177 | about 85.47 million | would land on the seesaw too, not played |
| **-352 to -337** | **62,163,000 to 62,163,560**, start x 1048 to 1096 | **far pan and the movie's exit** |

**How to get there**
- Facing -346 cannot be reached with the stick alone. First walking frame about 0x1000 beside it, then two frames of turning (0x800 each), and a slightly slanted stick in the crouch frame (`s07_chain22.py`).
- Start x is moved west with slanted sticks in the first long jumps (`s07_refine3.py`). Heads: `runs/s07/h22a.json`, 5 of them.
- Last long jump at poll 2300, stick back at 2301 and 2302. A landing frame moves him with the speed from *before* its x0.98, and without the stick with the old velocity (`mario_actions_moving.c:334-348`, `1725-1731`).
- About 10 slowdowns (stick back in landing frames) at poll 2273 or later. Earlier ones make the jump at poll 2272 hit a floor.

## 3. Results from power-on (fresh process, input only, 5000 VI watched)
The sticks were aimed from save states of the input-only run (tooling). Plans were kept only when the step worked from the state: 24 of 79 random ones. The rest missed the narrow speed window.

| 24 random inputs, one head, seed 11 | Count |
|---|---|
| Far step, pan place and warp start as planned | 24 of 24 |
| Long DMA at VI 4994 | 11 |
| No long DMA, but the game stops at the same frame | 12 |
| No long DMA at first, stops for 2594 VI, then goes on | 1 |
| **Goes on at once** | **5 of 24** (4 load Castle Grounds at VI 5038, one at 5045) |
| Save block changed | 0 |

- Before that, 2 of 2 other inputs also went on at once (`try22/po_0.txt`, `po_4.txt`). Together 7 of 26. S-05's head: 14 of 41.
- `exit_best.json` and `exit_12.json` were replayed with all memory writes blocked (`verify/replay_inputonly.py`): Castle Grounds at VI 5038 in both, game running at VI 6946 and 6952.
- **Stereo control:** two of the inputs behind the movie's own menu, one that goes on and one that stops. Both do the same step and exit, neither derails, both reach Castle Grounds. So the stops come from the sound glitch.
- What happens in the 12 stops without a long DMA was not looked at.
- **R must be held after the derail:** with R released from poll 2305 the same input stops for good.

- **Both interpreters instead of the recompilers** (`s07_play_int.py`, `ctl/int_*.txt`): step, far place and warp start are the same. In stereo he reaches Castle Grounds. In headset mode this input stops at the glitch, watched for 400 VI.
  So the movement does not depend on that setting, the outcome of the glitch does, as in N-06.

## 4. What it costs and what is left
- The time from derail to Castle Grounds is now 44 VI: 20 game frames of warp delay (`level_update.c`, `sDelayedWarpTimer = 20`) and the fade. I see nothing left to shorten there.
- The derail itself is 18 VI later than with the S-05 head, because it waits for the elevator to turn. The exit cannot come earlier than that turn.
- **A new hit search is needed.** Old pictures, sound lists and plan pools do not fit. Whether key hits are as common here is not known. All inputs use one facing and nearly one speed, so pictures can only change through the camera. That may make hits rarer.
- The pan is -0.22 (class -2, like S-05's best head). In the 13 inputs with a long read at VI 4994, 7 start at 7 different places between 0x1d4e30 and 0x1d51f8, and 6 far away from there (`s07_ends.py`). So the sounds do vary.
- Real console: not tested. Mario is 62 million units away, 20 times further than in the published movie. Whether other code minds that on a console is open.

**Other ways to shorten the exit that S-05 did not test**
| Idea | Price or result |
|---|---|
| Yaw shake of the camera during one far step | Needs damage or a shock (`camera.c:510-563`). I know of no source on the elevator. Not needed any more |
| Camera fixed further away, then a dive and one step | about 6,100 units of distance needed, by S-05's own numbers (L0). Not needed any more |
| Second step after the throw | dead: at y below -11,100 he goes into the water action, which cannot turn him (`mario_actions_moving.c`, `check_common_moving_cancels`) (L1, and seen in every run) |
| One step with 1 to 3 quarter steps in the landing action | no crash there, but none gives the exit (offline, up to 91 million) |

## Experiments
| Date | Engine and version | Command | Seed | Result |
|---|---|---|---|---|
| 2026-12-25 | offline | `s07_geom.py`, `s07_wall.py`, `s07_throw.py` | none | z -6100 dead, reviewer's exits have no floor |
| 2026-12-25 | offline | `s07_lattice.py 91`, `s07_lattice2.py 91` | none | one facing band with exit |
| 2026-12-25 | ares, plain, states | `s07_chain8.py`, `s07_chain9.py`, `s07_refine2.py`, `s07_try.py runs/s07/h1.json 0 20 1 4 runs/s07/try` | 81 to 92, 2, 3, 1 | facing -122: far pan, death warp |
| 2026-12-25 | ares, plain, states | `s07_chain22.py`, `s07_refine3.py`, `s07_try.py runs/s07/h22a.json 1 40 1 6 runs/s07/try22 2302 10` | 221 to 224, 1, 1 | facing -346: far pan and exit in 2 of 6 plans |
| 2026-12-25 | ares, vk, power-on | `s07_play.py` | none | 2 of 2 go on, Castle Grounds VI 5038 |
| 2026-12-25 | ares, vk, power-on | `s07_make.py runs/s07/h22a.json 1 25 11 24 runs/s07/rate 2302 10`, then `s07_rate.py runs/s07/rate 2 5000` | 11 | table above |

Two versions of the planner were wrong first: `s07_plan2.exe` used the speed after the x0.98 (far step 4 polls late), and the first lattice did not know the seesaw.

## Conclusion
Not disproved. The derail and the fast exit now happen together, from power-on, and the game survives in about a quarter of the inputs.
Next: a hit search on a copy of the farm with this head, and first a short test of how many different pictures and list ends it can reach.

## Review (skeptic, 2026-12-26, 1 AM)
Scripts `verify/sh_review_*`, logs `runs/sh_review/`. "Replayed" = from power-on in a fresh process, all RAM writes and states blocked, real pictures, watched to about VI 10000. New inputs were aimed with the track's own `s07_make.py` (save state, tooling). No web search, no second core.

| Claim | Verdict | Evidence |
|---|---|---|
| Derail at VI 4994 and Castle Grounds at VI 5038, input only, L4 | **holds** | `exit_best.json` and `exit_12.json` replayed twice each, equal results, still running at VI 10300. Flags stay 0, as stated. Also with 8 MB (`exit_exp.txt`, to VI 6500) |
| Stereo control | **holds** | own controls of both files: same step, same exit, no derail |
| Step and exit are repeatable | **holds** | 27 new random inputs on three heads: 27 of 27 make the step and start the warp |
| 5 of 24 (7 of 26) go on at once | **holds, looks better than stated** | recounted from the logs. My 27: 11 go on at once, all with Castle Grounds at VI 5038, 1 comes back after 527 VI, 15 stop for good. Together 18 of 53 |
| 133 VI faster than v3 at Castle Grounds | **holds** | v3 replayed in full: derail 5011, Castle Grounds 5171, Grand Star 11024. It is a gain only with a key hit, and none exists here |
| The camera's rounding gives the far pan | **holds** | own calculation with the game's tables (`sh_review_round.py`): 25 of 25 logged camera places within 1 unit |
| z -6100 is dead | **holds (L1)** | wall, `mario_step.c:277` and the arithmetic checked. No emulator test |
| The exits in my S-05 review do not work | **holds** | that review was wrong there. The planner left out the shift in x, and no "exit" solution in its files has a floor after it |
| Five usable heads | **weaker** | see below |
| R must be held after the derail | **holds for one input** | `exit_R0.txt` stops for good |
| Movement does not depend on the interpreter, the glitch does | **holds** | CPU or RSP interpreter alone: same step and warp start, then a stop (watched about 600 VI) |

**Only some heads work with the planner as it is.** Plans of `h22a.json` that worked from the state:
| Head | Worked |
|---|---|
| 0 | 0 of 37 |
| 1 (used by the track) | 16 of 113 (track: 24 of 79) |
| 2 | 6 of 14 |
| 3 | 0 of 59 |
| 4 | 5 of 495 |

On heads 0 and 4 the real speed is about 0.06 to 0.11 % below the planned one (about 40,000 to 70,000 units), far more than the window of 560 units. My guess is a small error in the start speed that grows with every jump (L0). Correcting it per head should make them usable, but I did not test that.

**Warning for the hit search.** In the S-05 setup nearly all first long reads start in the audio list buffer (S-06: 6152 of 6160). Here only 3 of my 19 derails and 7 of the track's 13 do; the others start all over memory (`sh_review_ends.py`). The offline model of S-06 starts from the list end, so it may not fit most derails of this setup. Count this first.
The pictures do vary: 17 different ones in those 19 derails. 12 of the 19 first tasks write outside the audio heap, none near the save flags.

**Not checked:** why 8 of my 27 (track: 12 of 24) stop without a long read, the crash when walking at this speed (read only), the facing table and the lattice search, the limit of 2.36 million, anything on a console.

## Second review (skeptic, 2026-12-26, 4 AM)
Own player `verify/xr_play.py` (jobs `runs/xr_review/jobs*.txt`, one line per run with `verify/xr_sum.py`), logs `runs/xr_review/<name>.json`. Every run is a fresh process from power-on. The library is behind a whitelist: start, frame, input list and reads only.
ROM SHA-1 checked, blank EEPROM, real pictures. VI = video frame from power-on, about 60 per second. No console and no emulator of another family was used.

- **Castle Grounds at VI 5038 by input alone: holds (L4, recompiler setting).** `exit_a`, `exit_b`: derail VI 4994, Castle Grounds 5038, watched to VI 9995 (5001 VI after the derail), game running, longest stop 30 VI. 2 of 2 equal.
- **Stereo control of the same length** (`exit_st`, only 22 menu polls differ, `verify/xr_prep2.py`): no derail, Castle Grounds at the same VI 5038. The earlier controls used the movie's menu, which is 53 polls shorter.
- **New limit of this exit.** From poll 2304 to 2325 Mario has no floor under him (floor pointer 0, `runs/xr_review/floor_exit.txt`). In run v3 the pointer is never 0 from poll 2280 to 2400 (`floor_v3.txt`). Junk that sets `gShowDebugText` (0x8032D598) stops the game in that time,
  because `debug_print_speed_action_normal` (`mario.c:1232-1251`) reads the floor without a check. So this exit does not go together with the stage select of S-10, see the review there.
