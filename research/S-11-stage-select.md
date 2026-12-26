---
id: S-11
title: Opening the game's own stage select by controller input, then Bowser 3
level: L4 for the rr setting only (both recompilers). In ii8 L2 (state plays write the byte, all of them stop the game). Nothing in ri, ir, ii
version: us
status: confirmed in one emulator setting (rr, also with exact audio lengths there), open for the accurate settings. Reviewed by a skeptic (2026-12-26) - the three rr files stand at L4, nothing in ii8
time_saved_estimate: measured 3565 video frames (about 59.4 s) against run v3, both in rr. The run shows no credits, see "What the ending is"
---
# S-11 Stage select by the headset glitch

2026-12-26. US ROM only (sha1 9bef1128...). VI = video frame from power-on (about 60/s), poll = controller poll (30/s).
Builds: `external/n64headless_vk` for rr, ri, ir, ii. `external/n64headless_xr` with knob a=2 for "ii8" (both interpreters, audio lengths in steps of 8).
Scripts `scripts/ss_*`, data `runs/ss/`. No web search, no download.

## Answer
1. **Yes, in rr.** `runs/stagesel_run_1.json` goes from power-on to the Grand Star with controller input only. The stage select opens at VI 5184,
   Bowser 3 loads at VI 5190, **last input VI 7453, Grand Star VI 7459**. v3 has 11018 and 11024, so it is 3565 frames shorter. L4, one emulator setting.
2. **It does not work in ri, ir, ii or ii8.** The best console model we have is ii8, so this is not evidence for a real console.
3. **The run ends without credits.** While the debug byte is set, the Grand Star leads back to the stage select, not to the credits (`level_update.c:826`).
   From there stage 25 shows the "The End" cake (`runs/stagesel_run_1_theend.json`, last input VI 8995).
4. **Stage 25 can be chosen at once** (`runs/stagesel_direct_1.json`, last input VI 5190). Bowser is never fought. Whether any of these three counts as finishing the game is a matter of opinion.
5. **ii8: the byte can be set by input from a save state, but the game stopped in all 774 plays.** The write is not the cause, a later audio task is. See step 5.

## Claim
A junk write of the derailed audio task sets `gDebugLevelSelect` (0x8032D58C) by controller input alone, the stage select opens, and Bowser 3 is played from it.
**Disproved if** 100,000 or more correctly paired pictures contain no place, or the price is above 500 emulator-hours.
**Budget** 5 hours, 11 emulators. Used about 4 h 50 min, normally 8 to 11 emulator processes, for a few minutes one more. At least 5.4 GB RAM free.

## Prior art
H-0006 names the byte. N-01 and S-10 forced it (L2). S-10 found no place in 19,357 pictures and expected 700 to 1,600 emulator-hours. S-01, S-04 and S-06 gave the steering method, S-09 the accurate settings.

## Step 1. What the ending is (forced byte, L2)
| Route | Last input VI | Result |
|---|---|---|
| Select, Bowser 3, Grand Star (`full_a/b.txt`) | 7490 | Grand Star 7496, then the stage select again. No credits |
| the same, then stage 25 from the second select | 9032 | "The End" cake |
| Select, stage 25 at once | 5227 | "The End" cake, no boss |
| no write (control) | | nothing opens |

- The credits need `WARP_OP_CREDITS_START`. That number has the bit 0x10 set, and with the debug byte on, every such warp goes to the stage select (`level_update.c:826`). I found no entry of the stage select closer to the ending than 34 (Bowser 3) and 25 (ending).

## Step 2. Open risks (forced byte, L2, rr with the CPU interpreter)
`ss_cache.py` seeds 21 to 30 (1,946 trials) and `ss_poke.py` seeds 41, 42.
- **Cache:** the line at 0x32D580 was dirty in 884 of 1,946 trials. The select opens only when it was clean: byte alone 103 of 118 clean, 0 of 125 dirty. (Numbers corrected in the review, from the final logs.)
- **Stops:** byte alone 10 of 243. Whole 32 bytes 67 of 302. Second half of the first line alone 30 of 246, profiler byte alone 11 of 245, text byte alone 6 of 242, last two words 3 or 4 of 245. An injection of the same size into a picture: 0 of 51.
- Nearly all stops are the game thread waiting for a message that never comes, not a CPU exception. Mario's floor pointer was valid, so `gShowDebugText` over no floor is not the cause.

## Step 3. Offline scan
Pictures were only paired with list ends of their own audio buffer, states of rr and ii8, FAST_BLOCKS=500, 30,000 instructions.
| Run | Pictures | rr pairs | ii8 pairs | Clean places |
|---|---|---|---|---|
| stored pictures | 7,819 | | | 0 |
| live.b (old focus) | 125,692 | 15.1 M | 17.0 M | counted under live.c |
| live.c (old focus, sets overlap) | 214,000 | 31.5 M | 53.1 M | 2 rr, 1 ii8 |
| live.d (right focus) | 149,594 | 22.0 M | 37.1 M | 0 |
| live.e (right focus) | 127,891 | | 84.3 M | 0 |
- Up to live.c the pictures were drawn with one fixed focus of the camera. 36 to 58 percent of those are not the picture of the real play. `ss_foc.py` models the focus, `ss_draw3.py` uses it (10 of 12 checked pictures equal the real play).
- Blind scanning gives roughly one clean place per 30 to 100 million pairs.
- **The first disproof condition was met for one set (live.d, 149,594 pictures, 0 places), not for the idea:** live.c has places, and one of them led to the run.
- Known fault in `ss_draw3.py`: it does not press a C button at poll 2197 (border of its own segments), so about 17 percent of its pictures carry a wrong camera pattern. The picture itself is real, the label is not.

**Guided search (`ss_guide.py`), the useful new method.** The written address is a smooth function of about 30 pixels: one brightness step in one pixel moves it by 0x10 to 0xB0 (`ss_tmp5.py`).
So the search takes pictures whose write lands near the byte and walks to neighbouring camera places that real C presses reach. The camera model has 0 wrong places in 40 checks.
24 processes, 524,890 pictures, 79.8 M ii8 pairs, about 6 process-hours (`runs/ss/log/guide.*.log`). It found clean ii8 places at the list ends 0x1D22E8, 0x1D21D0, 0x1D1F18 and 0x1D21F0.
The real play gives the drawn picture for 21930134, 3e4f4f0b, 75056843, 6af60ad8, f629a757, 0e59650b, d8937cd4, b3d8cb34 and 32db7a53, and six of these produced state hits.
The three blind ii8 runs together (174.5 M pairs, sets overlap) had one, and that one is not reachable. 6af60ad8 came out with a start at 0x32D580 and a non-zero reset timer in play, which is useless.
Mistake on the way: a C button held over two polls is one press for the game. Before that was fixed, some places were impossible (acdc3bda, c01a1567, 02f6c7b3, 74b38dd7).

## Step 4. rr: steering and the run
- Picture d0c74463, list end 0x1D5400, 32 bytes at 0x32D588. 618 variants, 11,307 sounds, 10 state hits.
- Power-on checks (`runs/ss/chk/*.rr.json`, 5000 VI watched): 6 lists checked, **4 open the stage select and stay alive** (70b9cd64, 01317923, 9e807b00, 1e8b4019). ccb45932 writes the byte, then its third task stops the game. eba9c0e5 gets another list end and writes nothing.
  All 6 come from the same picture and the same write, so this is one place, not four.
- `ss_fight2.py` searched the Bowser fight from the state of the power-on play (search only). `runs/stagesel_run_1.json` is the full list.
- Fresh process, whitelisted calls, no memory writes: `runs/ss/run1.rr.json`, and `verify/replay_inputonly.py` in `runs/ss/run1_inputonly.txt`. Both give 7453 and 7459. 0 stars, save flags 0, watched to VI 10471.
- **Stereo control** (`runs/ss/run1.stereo.json`, also `direct1.stereo.json`, `theend1.stereo.json`): the same lists without the headset choice have no derail, no select, no star.

## Step 5. ii8 and the other settings
**The run itself elsewhere** (`runs/ss/run1.*.json`, full list, power-on):
| Setting | Derail VI | Stage select | Grand Star | Game |
|---|---|---|---|---|
| rr | 4976 | 5184 | 7459 | goes on |
| ri | 4975 | none | none | goes on |
| ir | 4981 | none | none | stops |
| ii | 4981 | none | none | stops |
| ii8 | 4979 | none | none | goes on |

**Own places for ii8 (state plays, no RAM write).**
774 state plays write over the byte (in a few the value is 0): 168 from `ss_steer.py`, 606 from `ss_surv.py`. **All 774 stop within about 60 VI, before the select can open.** They are not independent: many repeat the same few pictures and sounds.
| Picture | List end | Write | Plays |
|---|---|---|---|
| 21930134 | 0x1D22E8 | 0x32D588 | 33 |
| 3e4f4f0b | 0x1D22E8 | 0x32D588 | 25 |
| 75056843 | 0x1D21D0 | 0x32D588 | 3 |
| d8937cd4 | 0x1D21F0 | 0x32D580, reset timer 0 | 510 |
| 32db7a53 | 0x1D21F0 | 0x32D580, reset timer 0 | 194 |
| 6af60ad8 | 0x1D21D0 | 0x32D580, reset timer set | 9 |

- **Why they stop** (`ss_why.py`, 3 hits): the third derailed audio task never ends, the RSP loops, and the graphics task behind it never starts. Putting all 8 words back one frame later changes nothing.
- **The write itself is harmless in ii8** (`ss_force8.py`, forced, L2): a play that survives in ii8 (list 1e8b4019) with the bytes of real hits stored in the frame of the derail opens the stage select at VI 5187 or 5188 and goes on.
  List 1e8b4019 with 13 real blocks, each at 2 moments: 22 of 22 plays with a non-zero byte and a clean reset timer open the select and stay alive. Byte 0: no select, alive (2 of 2). 6af60ad8, which sets the reset timer: stops (2 of 2). Without a write: no select, alive.
- **What decides survival** (`ss_surv.py` seeds 701 to 703, 412 plays without the byte): 28 survive. By the list end of the second derailed task: 0x1D78D0 19 of 82, 0x1D7BF0 4 of 15, 0x1D8870 1 of 1, 0x1D7740 3 of 72, 0x1D80A0 1 of 86, everything else 0 of 156.
- That is not the whole rule: 45 plays that write the byte had one of the two better second ends, and all 45 stopped. Picture and first list end must matter too. d8937cd4 survives with the first end 0x1D2310 (12 plays), never with 0x1D21F0.
- Buttons in the last 9 polls do not change the later tasks (`ss_third.py`, 376 tries, 32 hits, always the same second list end).

## Failures and dead ends
- Fixed-focus drawing (see step 3), a "facing" theory in `ss_face.py` (wrong, the pan distance matters), and blind scanning in ii8.
- rr place a771a098 fits 29 of 30 states, but none of 385 movement plans reaches its camera place.
- 9856fef6 looks good in ii8, but the real play gives another picture (1a2f7663).

## Not proven
- Anything outside our ares build in the rr setting. No second core, no console. S-09 gives reasons to trust ii or ii8 more than rr, so I would not expect run 1 to work on a console.
- That a Grand Star without credits, or stage 25, counts as finishing the game.
- The fight is searched, not optimal: 33 to 157 tries per stage, 8 stages (`runs/ss/fight.g1.log`).
- ~~No `skeptic` review yet.~~ Reviewed, see the end of this page.

## Next experiment
ii8 only: more places, not more hits at the same place. Let `ss_guide.py` run on (it found about nine reachable places in 6 process-hours), take each new place to about 20 different hits with `ss_steer.py` and `ss_surv.py`, and drop it if none survives.
A forced survival test per place first would be cheaper. I have no measured price: the share of places that survive is unknown, 0 of 6 so far.
Then play Bowser 3 with `SS_SET=ii8` and `ss_fight2.py`, which is ready but was not run in ii8.

## Files
`runs/stagesel_run_1.json` (Grand Star), `runs/stagesel_run_1_theend.json`, `runs/stagesel_direct_1.json`. Checks `runs/ss/run1.*.json`, `direct1.*.json`, `theend1.*.json`, `*_inputonly.txt`, pictures `runs/ss/run1_*.png`. Hits `runs/ss/chk/`, logs `runs/ss/log/`.

## Review (skeptic, 2026-12-26, 10 AM)
Own player `verify/yr_play.py` (bare library calls: start, setting, frame, input list, reads; no state, write or hook function is ever looked up). Every run is a fresh process from power-on with real pictures, blank EEPROM and the ROM hash checked.
Logs `runs/yr_review/s11_*.json`, one line per run with `verify/yr_sum.py`, pictures `runs/yr_review/pic/`. VI = video frame from power-on, about 60 per second.

**Verdict: stands, L4 in rr only. For ii8 it stays L2. One part is better than the page says: the run does not need the old audio lengths of rr.**

| File, setting rr | Replays | Select VI | Last input | Grand Star | Stage 25 | Watched to |
|---|---|---|---|---|---|---|
| `stagesel_run_1.json` | 2 of 2 equal | 5184 | **7453** | **7459** | no | 12454 |
| `stagesel_run_1_theend.json` | 2 of 2 equal | 5184 | **8995** | 7459 | 8995 | 13996 |
| `stagesel_direct_1.json` | 2 of 2 equal | 5184 | **5190** | none, no fight | 5190 | 10191 |
| v3, for comparison | 1 | | 11018 | 11024 | | |
| ac_2, for comparison (S-09 review) | | | 11605 | 11611 | | |

- "Equal" = same first writes, list ends and the same game state (timer, level, Mario) in every video frame. One replay used the normal core, one the research core at rest. Screenshots differ slightly between replays (noise of the video output, sometimes one frame late).
- Stereo controls of all three lists: no derail, no write, no select, no star. They differ from the runs in 22 polls of the menu only (`verify/yr_lists.py`).
- Other settings, run 1, one replay each: as in the table of step 5. ri and ii8 go on without the select, ir and ii stop.

**Is the ending real?** Yes for the picture. I let v3 play through its credits to the end (`v3_rr_until25`). The "The End" cake after stage 25 is the same picture: mean difference 0.49 of 255, no pixel off by more than 24 (`verify/yr_endpic.py`, lines 25 to 180).
The junk also switches on the debug text and the profiler bars, so numbers stand over the picture. The credits themselves are never shown. The run 1 file alone ends at the stage select, not at an ending.

**Measured time after one forced write (step 1):** holds. `ss_full.py` stores 32 bytes once at VI 5012 and has no other write; the logs show exactly one, and none in the control. The numbers 7490 / 7496 are from input after that. The real run now replaces them.

**Did the scan pair pictures with sounds of the same buffer?** Yes (`verify/yr_pairs11.py`). All recorded rr ends lie in the second buffer, all 12,534 recorded ii8 ends in the first, and every place found is on the right side. Only the first test run live.a was mixed up; the page does not count it.

**Corrections**
- **The run does not depend on the old audio lengths of rr.** With exact lengths in rr (knob a=1) all three files give the same times (`s11_*_rr_a1_full`, watched 5000 VI after the last input), stereo control clean. v3 loses its write there. Exact lengths rounded up to 8 also open the select (`s11_run1_rr_a4`, short check).
  It is still tied to one timing: the write is lost with a=2, a=3, p=1, p=8, s=1 and j=4000 in rr, and in every setting with a CPU or RSP interpreter. So this is no evidence for a console.
- Cache trials: the final logs have 1,946 rows, not 1,752 (corrected above). The conclusion is the same.
- "All 774 plays stopped" is right as a count (168 + 606), but weak as evidence: the 168 have only 13 different combinations of picture, list end and RSP state, and the 606 only 18 combinations of picture and first two list ends. 589 of the 606 come from two pictures (d8937cd4, 32db7a53) with the same first list end.
- "The write itself is harmless in ii8" (22 of 22) used CPU stores, which cannot be lost in the cache. For 3e4f4f0b the CPU never saw the byte in 5 of its 20 real hits. So the 22 of 22 is an upper limit. The part "it does not stop the game" holds for that one play.

**Not checked:** the camera model, the Bowser search, why the third task never ends (read only).
