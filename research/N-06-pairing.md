---
id: N-06
title: Pairing pictures with sounds, and the first input-only writes into the save flags
level: L4 for one complete input-only run built on hit 2 (one emulator, one build). The write is L3. NOT reproduced on BizHawk Ares64 or with our interpreters
version: us
status: open, reviewed. The text below is wrong that no hit survives - hit 2 stands still for 4180 video frames and then plays on to the credits
time_saved_estimate: none. The complete run is 12.4 s slower than the published US movie in the same build
---
# N-06 Can pictures and sounds be paired offline?

2026-12-25. US ROM only, headless ares v148 with real pictures (`external/n64headless_vk`), empty EEPROM. Poll = controller read (30/s).
VI = video frame (about 60/s). Scripts `scripts/pair_*`, logs `runs/pair/`. **No skeptic check: this track had no way to start one.**
"Power-on" below means: fresh process, input only, no state, no RAM write, no hook. The input before poll 2249 is the published US 1 Key movie with the headset menu in front.

## Answer
- **Naive pairing** (sound recorded with one camera, picture from another): **30 of 100** unseen pairs had the predicted first write. Shuffled predictions
  already give 16%. By the fixed rule this is neither GO nor STOP. For writes into 0x8000 to 4 MB it was 0 of 7.
- **Corrected pairing** (only pair runs of the same sound class): **95 of 100** new pairs, list end 100 of 100. Shuffled: 21%.
- **The model is not the problem**: with the run's own picture and sound it was right in 100 of 100 and 98 of 100.
- **Input alone can write the save flags.** Two different inputs, each replayed twice from power-on, write 32 bytes at 0x2076F0. Flags at 0x80207708 become
  `80deb6b2` (key 1, key 2, upstairs door) and `a7c09820` (key 2). The same inputs in stereo do not derail.
- **No hit survives.** The game stops at once in every hit. The CPU does not crash: the *second* audio task derails too and never ends. This is now the open problem.

## Claim
The first derailed write is a function of picture and sound, and the two can be recorded apart and combined offline.
**Disproved if** under 10 of 100 unseen pairs have the predicted first write (STOP). GO at 50 or more. In between: reprice. Rule fixed before the test.
**Budget** 2.5 hours, 6 emulators.

## Prior art
N-04 (idea and decision rule), N-01 (save flags as target, 0 of 3103 derails hit it), N-05 (sound pool), `rsp-natural-pictures.md` (survivors). No new web search was done.

## 1. Which inputs are separate? (power-on)
| Input | Picture | Sound |
|---|---|---|
| C-down in the last polls (tail 52 to 61) | same | changes |
| C-down instead of C-left or C-right at the same poll | same | same at tail 59 and 61, not always at 57 |
| Turn and stick-sign choice, same timing | changes | same, or 10 to 30 words of the list differ. Only 2 to 6 pictures per timing |
| Moving a speed decay (stick back) between landing frames | often same (search states, L2) | changes |
| Camera (first R poll, C-left, C-right earlier) | changes | **changes too** |

What a camera change does to the sound: the music is shifted in time (5 offsets seen), the 16 note slots come in another order, and one Mario voice note gets another pitch.
"Sound class" (`pair_class.py`) = list length plus notes per slot. Inside a class what still differs is the low bits of the RSP accumulators (`runs/tmp/pair_t14.py`).
That mostly matters when the address bank comes from sample noise (0x??fff8). It explains most but maybe not all of the misses.

## 2. The fixed test
Pairs, predictions and scoring were written to disk before the pairs were played (`A_pred.jsonl`, `B_pred.jsonl` 5:29 PM, first pair result after that).
| | Arm A: naive | Arm B: same sound class |
|---|---|---|
| Recordings | 50 late button variants, one camera | 88 sounds in 7 classes |
| Pairs played, derailed | 100, 100 | 100, 100 |
| Distinct real outcomes | 70 | 57 |
| List end right | 17 | 100 |
| **First write right (address and length)** | **30** | **95** |
| - real run writes nothing | 15 of 43 | 43 of 43 |
| - fixed address | 6 of 36 | 38 of 38 |
| - address from a vector register | 9 of 21 | 14 of 19 |
| Chance (shuffled predictions) | 16% | 21% |
| Model with its own picture and sound | 100 | 98 |

Files: `A_score.txt`, `B_score.txt`, `pair_score2.py`. Seeds 6201 and 6202. Arm A uses 40 cameras, arm B 20.
- All 70 misses of arm A are pairing errors: 83 pairs had another list end, 3 more had the right end but another write.
- Arm B was designed after looking at earlier power-on runs, but its pairs are new.
- Limits: all pairs use one or a few movement plans. One picture (hash 14e764bc, a flat strip) is mispredicted and was excluded beforehand.

## 3. Guided search
Because the address mostly hangs on (picture, list end, register state) and those states recur, one picture can be tested against *all* list ends and 45 known states offline
(`pair_farm.py`, 5085 pairs per picture). A picture that can hit is then tried with 143 late C-down patterns (`pair_steer.py`). Both start from save states: **L2, search only**.

| Step | Count | Log |
|---|---|---|
| Movement plans played by the farm | about 11,000 | `farm.*.log`, `farmsum.txt` |
| Real derails | about 9,550 | |
| Distinct pictures | 4,709 | |
| Offline evaluations | about 31.7 million | |
| Pictures with a predicted key-area write | **3** (3e0aa760, 4acd668a, 4f3aef30) | `farm.*.jsonl` |
| Farm derails with a real aimed write before steering | 0 | |
| Steering derails on those 3 | about 10,000, plus 715 inside the farm | `steer.*.log`, `steersum.txt` |
| Aimed writes seen from a state | 18 in steering plus 2 in the farm, 13 of the 18 with a key or door bit | |
| Pictures that gave an aimed write from power-on | **1 of 3** | `chk_*.txt`, `acd_*.txt` |

- 4acd668a wrote at 0x207700 from a state (2 patterns, no key bit) but **not** from power-on: same list end, no write. L2 only.
- 4f3aef30 never hit: the right list end came with another register state.

## 4. The hits (from power-on)
| File | First derailed task | Flags word | After |
|---|---|---|---|
| `runs/pair_hit_1.json` | 0x20 bytes at 0x2076F0, VI 5011, poll 2311 | 00000000, no key (star bytes changed) | stops at timer 2313 |
| `runs/pair_hit_2.json` | same | **80deb6b2: key 1, key 2, upstairs** | stops at timer 2313 |
| `runs/pair_hit_3.json` | same | **a7c09820: key 2** | stops at timer 2313 |

- Each: 2 of 2 replays in fresh processes agree; stereo control (menu polls 151 to 181 differ): no derail (`hit2_*.txt`, `hit3_*.txt`, `cand_0_*.txt`).
- 13 key-bit hits of the state search were played from power-on: 11 gave key bits there too, 2 did not (`chk_*.txt`). All 13 stop.
- All power-on hits use one picture (3e0aa760) and one list end (0x1d1f40). They are not independent finds.
- The 900-frame check fails for all of them.

**Why it stops** (`pair_freeze.py`, `freeze_1_1.txt`, hit 2): the first derailed task ends normally. The next audio task (list at 0x1d7d80) derails as well, then walks through
addresses from 0xdfffc0 upward, beyond the 4 MB, 8 bytes at a time, reading 256 rows each step. No faulted thread; the game loop just waits for the RSP. How a real console behaves here is unknown.

## 5. What failed
- Inputs in the last 5 polls and after the derail do not save it: 900 variants from a state, 697 derailed, 539 kept the write, 0 went on (`pair_after.py`; its logs `after.*.log`).
- A pure all-pairs run (654 pictures x 193 list ends x 61 states, 7.7 million evaluations, `price1.txt`) had 0 key hits. The farm was needed.
- 1 MB sprays also set key bits (3 of 6 tried from power-on, `spray_*_a.txt`) but overwrite the game itself. Dead, not useful.
- Cutting offline runs at 8000 RSP instructions or less loses all writes near the target. 30000 keeps 128 of 129.

## 6. Price
Measured: 3 key places in about 9,000 emulator-seconds of farming, then about 7,000 of steering, for 1 picture that works from power-on. That is roughly 4 to 5 emulator-hours per
such picture. Earlier work found 17 of 195 natural triggers survive (9%, `rsp-natural-pictures.md`). If that holds here, one surviving hit costs about 50 emulator-hours, or about 8 hours with
6 emulators. **This rests on one success and a survival rate borrowed from other triggers**, so it can be wrong by several times. The earlier estimate was about 1000 hours per key hit before
survival (N-04). With the measured naive rate of 30% (0 of 7 in low RAM), all-pairs evaluation is not worth it; with known sound states it is.

## Deviations
- Step 1 asked for about 50 cameras and 50 late variants for every plan. Done for the test plan only; other plans had fewer.
- For about 15 seconds at a time a seventh emulator may have overlapped with the six allowed, when a replay was started by hand.
- The guided search replaced "evaluate all pairs", because naive pairs are only 30% right.

## Next experiment
Do not aim for more key writes on this picture. Find **more pictures** with a key place and choose movement plans whose *second* audio task is harmless:
record picture and sound at the second task as well, run the offline model on it, and only steer places where it ends. Then replay survivors from power-on for 900 VI and join them to N-07.

## Review
Skeptic, 2026-12-25. Own scripts `verify/ext_review_*`, logs `runs/ext_review/`. US ROM (SHA-1 checked). VI = video frame.
**Verdict: the pairing test and the write stand. "No hit survives" and "never ends" are refuted. The hit is worth more than reported, and also more fragile than reported.**

**Hit 2 comes back.** The checks here stopped too early (120 frames without progress, and 24 frames in `pair_after.py`). With a long watch the second derailed task ends:
the game stands still from VI 5015 to 9195 (4180 frames, 69.7 s), then goes on with flags 80deb6b2 (`fz_hit2.txt`). The task makes 130,551 long reads
from 0xdfffc0 up to 0xefff68, beyond the 4 MB, and then stops.
- I joined it to the N-07 route without any RAM write (`ext_review_build.py`, states only while building). **`runs/ext_review/hit2_full.json` is a full input file from
  power-on: Bowser in the Sky, Bowser 3, Grand Star VI 16601, credits VI 18083.** 2 of 2 replays in fresh processes (`full_po1.txt`, `full_po2.txt`). **L4.**
- Controls: same input in stereo (24 menu polls differ) has no derail, flags stay 0, Mario never leaves the Castle Grounds (`full_stereo.txt`).
  Same input with the flags set back to 0 right after the write (RAM write, L2): same stand-still, never enters the castle (`full_cleared.txt`). So the written flags do it.
- It is not faster: 616 frames (10.3 s) behind the headset baseline, 743 frames (12.4 s) behind the published US movie without the headset menu (Grand Star VI 15858, `plain.txt`).
- Most of the file is not new input: polls before 2249 and from Bowser in the Sky on come from the published movie (rcombs' resync).

**It does not carry over to other timing.**
| Setup | Result |
|---|---|
| Our build, recompilers, 4 MB | write, comes back |
| Same with 8 MB (hit 2 only) | same (`fz_expansion.txt`) |
| Our build, CPU and RSP interpreters | derail 4 frames later, other list end 0x1d1f48, **no write, hangs** (`fz_interp.txt`) |
| BizHawk 2.11.1 Ares64, power-on | **flags stay 0, game stops at timer 2313**, still stopped 14,000 frames later (`bh_full_run1.txt`) |

In BizHawk Mario and all three framebuffers are byte for byte the same as ours at the derail, but the game starts about 24 frames earlier and the audio memory differs (`bhcmp.txt`). So the
picture carries over and the sound does not. The survivor k 0 also stops there (`bh_k0.txt`). No L5. A console would need its own sound search.

**Pairing, recounted from the raw records (`pairs.txt`)**
- Pairs were written at 5:18 PM, predictions at 5:29 PM, first results after that. None of the 200 inputs had been played before in this track's power-on runs. No sign of tuning.
- 30 and 95 right, chance 15 and 21 %: confirmed. Simple rules do worse: "same write as the run that gave the sound" 6 and 23, "as the run that gave the picture" 21 and 38.
  Where both simple rules fail the model is right in 20 of 75 (A) and 51 of 55 (B). So arm B is a real result, not common addresses.
- Weak spot: arm B has 20 pictures from two movement plans, 57 distinct outcomes, and only 4 writes between 0x8000 and 4 MB (3 right; 2 of those 3 are sprays over the list itself). For the
  kind of write we need, that is 1 right out of 2.
- Hits 1, 2, 3 replayed: same write, same bytes, stereo controls clean for 1,300 frames.

**Survival**
- 900 variants "0 went on" says nothing: the base input of that test (`cand_key.json`, same file as `chk_1_1.json`) has the same tail as hit 2 and comes back itself after 4180 frames.
- All hits from power-on with 5,000 to 9,000 frames of watching: 10 distinct outcomes that change the save block (second list start and bytes), **1 comes back** (hit 2 and one other input, same outcome).
  A new steering search of mine (3 emulators, about 10 minutes, from states) gave 4 more hits; 3 of them also write from power-on, none came back.
- The "13 key-bit hits" are only 12 different inputs.
- Random derails of arms A and B, power-on, up to 5,000 frames: 79 played, **18 (23 %) go on at once, 5 more after 3,497 or 4,500 frames**, 56 not. The 9 % used in the price is too low
  for these movement plans. They are few plans, so 23 % is not general.
- Price from that (estimate, one key picture behind it): about 20 emulator-hours for a hit that goes on at once, not 50. Could be wrong by five times.

**Not checked:** the farm and steering totals, the 3 candidate pictures, the "own picture and sound" score, a real console.
