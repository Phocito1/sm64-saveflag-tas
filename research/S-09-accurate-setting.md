---
id: S-09
title: A save-flag write that survives in the build with both interpreters
level: L4 for the two full files, see each claim
version: us
status: confirmed in our ares build in all four CPU/RSP settings. Not in BizHawk, not on a console. Reviewed by a skeptic (2026-12-26) - both files stand at L4, but "the interpreter setting is right" is weaker than written
time_saved_estimate: none (587 VI slower than v3 in the recompiler setting). The gain is reach, not speed
---
## Answer
- **Yes, there is an aimed write that survives outside our recompiler setting.** `runs/saveflag_run_ac_1.json` goes from power-on to the Grand Star in the interpreter setting (ii). Input only, 2 of 2 equal. L4.
- **`runs/saveflag_run_ac_2.json` does so in all four settings of our build** (rr, ii, ri, ir), 2 of 2 equal in each, and once in ii with 8 MB. The same file, no change per setting. L4.
- It is **slower than v3**: last input VI 11605 against 11018 in rr. It is faster than the published US movie in the same setting (table below).
- **The current best run v3 depends on an emulator error.** In rr the game gets old values from the audio length register. With that single error removed (knob a=1) v3 loses its write
  (S-03 lines 113, 140), and it has no write in ii, ri or ir. By our rule "discard behavior that exists only because an emulator is wrong", the v3 **file** is not a valid result for a console.
  Fair warning: ac_2 also loses its write in rr with a=1. So a=1 shows how fragile a file is as well as removing the error. What counts is that ac_1 and ac_2 write in ii.
  The **glitch** does not need the error: ac_1 and ac_2 write in ii, which has no such old values.
- **Still not shown:** that any file works on a console. One extra clock per SP DMA row loses ac_2 too, and it does not write in BizHawk.

## Words
rr = CPU and RSP recompiler (setting of v3). ii = both interpreters. ri = CPU recompiler, RSP interpreter. ir = the opposite. All are our ares v148 headless build.
VI = video frame from power-on, about 60 per second. Poll = one controller read. List end = address where the audio command list ends. "State" as evidence = own save state, research only, L2.
Knobs belong to the test build `external/n64headless_rob`: a=1 exact audio length reads, s = extra clocks per SP DMA row, j = clocks between steps (normal 4096).

## Claim
With controller input alone, one aimed DMA write of the derailed audio task sets the save flags in the interpreter setting, and the game goes on to the Grand Star.
## Disproved if
The file does not reach the Grand Star in a fresh process with every write, state and hook blocked; or its stereo control also gets the flags; or the write only appears with a save state.
None of these happened.
## Search budget
4 hours wall time, at most 7 emulators. Used: 12:01 AM to about 3:05 AM on 2026-12-26.
**The limit was broken for a few minutes around 1:07 AM: up to 11 emulator processes of mine** (5 steering, 3 calibration, 3 checks). I then stopped some.
The steering and camera scripts also hold more than one console object per process; I counted processes.
## Prior art
`S-01-fast-hit.md` (pictures, offline model, route of fast_4), `S-02-route-speed.md`, `S-03-robustness.md` (first split of the settings, 5442 derails in ii without a hit), `rsp-derail-analysis.md`. No web use.

## 1. Why the register state differs
Input B (`runs/fast/po/farm.357_0.json`) from power-on in each setting. Same picture (b8ef2c8e), same game timer 2315 at the derail (`runs/ac/cap_B_*.txt`):

| Setting | Derail VI | List end | State key | First write |
|---|---|---|---|---|
| rr | 5019 | 0x1D1F20 | 1a6f1f9459 | 32 bytes at 0x2076F0 (save flags) |
| ri | 5017 | 0x1D1F40 | 7024e01488 | none |
| ir | 5023 | 0x1D1F20 | c1fdd8a609 | 0x193D58 |
| ii | 5023 | 0x1D1F20 | 7024e01488 | 0x193D58 |
| rr, a=1 | 5019 | 0x1D2040 | not compared | no save write |

**It is the input of the task that differs, not how the RSP runs it.**
- Our separate RSP model (`scripts/pool/rsp_pool.hpp`), fed with the memory of each setting, gives that setting's real first write in all 4 cases.
- In rr and ii the command list has the same length (0x1A20 bytes) but 91 changed blocks: sample addresses, resample and ADPCM phase, note slots (`runs/ac/diff_B.txt`).
- The differing registers (scalars 8, 13, 16-19, 25; vectors v2-v9, v11-v15) hold the last decoded samples of the last voice. They follow from the sample phase.

**Where that comes from:**
1. The game sizes each audio buffer from `osAiGetLength() / 4` and rounds to 16 samples (`external/sm64/src/audio/external.c:726, 757-765`).
2. In ares a CPU recompiler block may run up to 4096 clocks before the other chips catch up (`external/ares-src/ares/n64/accuracy.hpp`, `JitInterleaving = 2048 * 2`; `cpu/cpu.cpp:148-157`).
3. An AI **status** read forces the chips to catch up. An AI **length** read does not (`ai/io.cpp`, `AI::readWord`). So the game can read an old length.
4. Measured: of the first 26 length reads made at the same emulated instant in rr and rr a=1, **11 are old by one sample (4 bytes)**. The first is read 5 (212 instead of 208), during boot, before any input.
   ii reads 208 there too (`runs/ac/same.txt`).
5. The first different buffer size is buffer 28 (2112 against 2176 bytes). Over the run 1720 of 4968 sizes differ between rr and rr a=1, 2489 of 4968 between rr and ii (`scripts/ac_sizes.py`, `runs/ac/sizes_rr_rra1.txt`).

**Which one is right?** The old length is an emulator shortcut, so rr is wrong in this value (L1 from the ares source, plus the recordings).
We have no hardware document for the audio registers here, so "ii is right" is only the design of ares, not a proof. ii is also not a console: the RDP takes no emulated time and the memory bus has no contention (S-03, step 2).

## 2. Search in ii
**States are exact in ii.** Unlike in rr, a loaded state gives the same derail as power-on: full RSP state equal in 4 of 4 (`runs/ac/fid.txt`), pattern tree equal to a direct play in 24 of 24 (`treetest.txt`), chains of 4 states equal (`treetest2.txt`).
Late C-down presses change the first derailed task only from 17 to 8 polls before the end of the tail (`window.txt`).

**Reachable states.** About 60 plan variants, about 350 sounds in each of 3 processes. For the plan kind `-4_2236_8_5960_-3410000.0` four RSP states make up about 97 % (`runs/ac/joint`, `calib.11` to `.13.log`).

**Stored pictures against those states**, offline, `FAST_BLOCKS=500`: 9,960,355 cells, 73 states, 16 places, all from two pictures (`runs/ac/scan2.log`, `places.jsonl`):
a702f24a at list end 0x1D1E10 and 6859f5c9 at 0x1D1E20. Both hit with all four common states and set the flags to 4a17278e (upstairs door open, moat drained, 64 stars). So only the list end has to be steered.

| Step | Seeds | Result |
|---|---|---|
| Steer 6859f5c9 in ii | 111-114, 121-124 | several hundred sounds, the exact list end never came, no hit |
| Steer a702f24a in ii | 131-135 | 3 hits (1 in 132, 2 in 134; the two of 134 are the same speed decays) from about 1400 sounds. All go on in the short watch, L2 |
| Vary the cameras of both pictures (`ac_cams.py`) | 1-4 | 37 cameras in 11 pictures with the same kind of place |
| Steer all those cameras in ii (`ac_steer2.py`) | 201-207 | 55 inputs with the right list end, L2 |
| The first 41 of them from power-on in rr (`ac_dual.py`) | same | 11 set the key bits, 10 of these go on (`runs/ac/dual/*_rr.json`) |
| Five of those 10 from power-on in ii | same | all five set key bits, **one goes on** (d207_1), four stop the game |

**From power-on, 5200 VI watched, input only:** `runs/ac/po/h132_0.json` in ii, derail VI 5015, one write of 6 rows of 528 bytes from 0x207398, flags 4a17278e, longest stop 31 VI, 2 of 2. The stereo control has no derail and flags 0.

## 3. Full files
Both use the hit up to the landing at Castle Grounds (poll 2392) and then the stored route of `runs/saveflag_run_fast_4.json` (same flags, same landing poll), joined by `scripts/ac_join.py`.
Nothing had to be adapted: loading ends at another VI but at the same poll. Replay: `scripts/ac_replay.py`, which is `verify/replay_inputonly.py` with the setting switched.

Time = VI from power-on, last input / Grand Star.

| File | ii | rr | ri | ir | ii, 8 MB |
|---|---|---|---|---|---|
| `saveflag_run_ac_1.json` | **11608 / 11614**, 2 of 2 | no write | no write | no write | 11608 / 11614 |
| `saveflag_run_ac_2.json` | **11608 / 11614**, 2 of 2 | **11605 / 11611**, 2 of 2 | 11603 / 11609, 2 of 2 | 11608 / 11614, 2 of 2 | 11608 / 11614 |
| v3 (best run) | no write (S-03) | 11018 / 11024 | no write (S-03) | no write (S-03) | not run |
| Published US movie | 15860 / 15866 | 15852 / 15858 (S-04) | not run | not run | not run |

- Logs: `runs/ac/full1_*.txt`, `full2_*.txt` (ri = `rspint`, ir = `cpuint`), `us1key_ii.txt`. All finished files reach the credits.
- **Stereo control** (menu set to stereo, all else equal): flags stay 0 and no Grand Star, ac_1 in ii, ac_2 in ii, rr, ri and ir (`full1_st.txt`, `full2_*_st.txt`).
- In ii ac_2 is 4252 VI (about 71 s) faster than the published movie in the same setting. In rr it is 587 VI (about 10 s) slower than v3, because its flags need the longer route.

**How far ac_2 reaches** (from power-on, `runs/ac/po/ac2_*.json`, `runs/ac/bh/*.log`, one run each):

| Setup | Result |
|---|---|
| rr, j=4000 | same write, goes on |
| rr, a=1 | list end 0x1D1E00, no save write, goes on |
| rr, s=1 | list end 0x1D1E40, no save write, goes on |
| ii, s=1 | list end 0x1D5010, no save write, game stops |
| BizHawk Ares64 (ares v138), interpreter | no write, game goes on |
| BizHawk Ares64, recompiler | no write, game stops |

ac_1 in BizHawk's interpreter setting: no write, game goes on.

ac_2 working in four settings is partly **selection**: I kept the one input of many that hits in both ii and rr. ri and ir were not selected for, they came for free.
It does not mean that the method has become robust to timing. a=1 and s=1 still lose it.

## Failures and mistakes
- **My first calibration, scan and steering were wrong.** The pattern tree stepped past the last poll without looking and recorded the second derailed task. I noticed because 4 predicted hits were not real. The data is in `runs/ac/wrong_task/`; do not use it.
- 20 known inputs of picture 6859f5c9 from rr played in ii: none hits (`known_6859.jsonl`).
- **Not explained:** picture 538dde79 is predicted to give 4a17278e in ii, but 3 of 3 inputs give 62f862fa there and the game stops. In rr the same inputs give 4a17278e and go on. So the offline model is not always right about the final flags.
- d205_0 has the right flags in ii, but the game stops. The model does not predict survival.
- `runs/ac/stale.txt` is inconclusive. `same.txt` replaces it.

## Limits
- One emulator build. ii, rr, ri and ir share the same RDP, DMA and audio code, so four settings are **not** a second core. This is L4, not L5.
- The hit has more writes than the aimed one: 528-byte rows around the save buffer, and 32 bytes at address 0 from the third task. I did not check whether a console would mind them.
- No skeptic agent was available to me. This needs one.
- No video was made.

## Conclusion
The mechanism does not depend on the recompiler's old audio length, but the v3 file does. ac_2 is the better file to show that the glitch is real, v3 is only the faster one in one setting.

## Next
1. Skeptic review of ac_2.
2. Search ii for a hit with v3's flags (80deb6b2), which allow the shorter route, and keep only inputs that also hit in rr.
3. Pick inputs by survival over many knob values (s, p, a, j) instead of by one setting.

## Review (skeptic, 2026-12-26, 4 AM)
Own player `verify/xr_play.py` (jobs `runs/xr_review/jobs*.txt`, one line per run with `verify/xr_sum.py`), logs `runs/xr_review/<name>.json`. Every run is a fresh process from power-on. The library is behind a whitelist: start, frame, input list and reads only.
ROM SHA-1 checked, blank EEPROM, real pictures. VI = video frame from power-on, about 60 per second. No console and no emulator of another family was used.

**Verdict: both files stand (L4, one emulator build). The cause is right for our build. That the interpreter setting (ii) is the correct one is not shown, and there is evidence against it.**

| Claim | Verdict | Evidence |
|---|---|---|
| ac_2 in all four settings | **holds, 8 of 8** | last input / Grand Star: rr 11605 / 11611, ii 11608 / 11614, ri 11603 / 11609, ir 11608 / 11614, two fresh runs each (`ac2_*_a`, `_b`). With 8 MB also in rr and ii (`ac2_rr_exp`, `ac2_ii_exp`) |
| ac_1 in ii only | **holds** | 2 of 2 (`ac1_ii_a`, `_b`); no write in rr, ri, ir |
| Stereo controls | **hold** | ac_2 in all four settings, ac_1 in ii, v3 in rr: no derail, flags 0, no Grand Star |
| v3 loses its write outside rr | **holds** | ri, ir and ii (2 of 2): no write, and the game stops in ri and ii. rr with a=1: junk over the save block (8037e20c), game stops |
| ac_2: a=1 and s=1 lose it, j=4000 keeps it, not in BizHawk | **holds** | `ac2_rob_*`, `ac2_ii_s1`, `bh/*.log`. One more: one clock per cartridge DMA (p=1) in ii loses it too (`ac2_ii_p1`) |
| Published movie 15860 / 15866 in ii, 15852 / 15858 in rr | **holds** | `us1key_ii`, `us1key_rr`. So in ii ac_2 is 4252 VI faster than the movie |
| Separate RSP model gives the real first write in 4 of 4 | **holds** | `ac_diff.py B` run again on the track's recordings |

**Does our best run depend on an emulator error?**
1. **The v3 file: yes, in the sense that it only works with a wrong timing history.** ares returns the audio length without catching up (`ai/io.cpp`, `AI::readWord`; `accuracy.hpp:10`). With exact lengths v3 loses its write.
   But the test proves less than it seems: v3 also loses it in ri, which has the *same* old lengths, and with one extra clock per DMA. The file needs one exact history of buffer sizes. Any change breaks it, a correct one or a wrong one.
2. **The glitch: no.** The derail came in all eight settings and knob values I played v3 with (`v3_*`, `xr_v3_*`).
3. **ii has practically no old lengths.** New test: a=1 in ii changes nothing for ac_1, ac_2 (2 of 2) and v3 (`ac1_ii_a1`, `ac2_ii_a1`, `ac2_ii_a1_b`, `v3_ii_a1`). This supports the track's explanation.

**But ii is probably wrong in the same register.** The page says there is no hardware document for the audio registers here. There is one: `external/sm64/include/PR/rcp.h:617` says of the length register "Bottom 3 bits are ignored".
- ares counts it down in steps of 4 bytes (`ai/ai.cpp`, `dmaLength[0] -= 4`). About half of all length reads are not a multiple of 8: 2462 of 4971 in ii, 2457 of 4967 in rr (`verify/xr_ailen.py`, `runs/xr_review/ailen.txt`).
- I built a private test core (`verify/xr_ares`, `external/n64headless_xr`, research only) that cuts the value to a multiple of 8. With its knob at rest it gives the normal result (`xr_ac2_ii_a0`).
- **With 8-byte lengths ac_1, ac_2 and the bare hit h132_0 all fail in ii, and v3 fails in rr.** ac_2 still works in rr, which I take for luck. Logs `xr_*`.
- Whether a console really counts in steps of 8 is L1: one line in a header, and my reading that it also holds for reads. Only a console or a hardware test can settle it.

So **no file of ours is shown to be valid for a console**, ac_2 included. ac_2 is the better evidence that the glitch is not a quirk of one setting. It is not evidence that a console would give this write.

**The extra writes** (open in "Limits"): the 6 rows of 528 bytes run without a gap from 0x207398 to 0x207FF8. That is the end of the graphics yield buffer, the save buffer, the graphics task stack and the first 0x2F8 bytes of the display list pool (`gGfxPools`, 0x207D00).
The game rebuilds the last one every frame, so I expect no lasting harm (L1).

**Not checked:** the search counts, the offline scan, picture 538dde79, the "11 of 26" count (read only).
