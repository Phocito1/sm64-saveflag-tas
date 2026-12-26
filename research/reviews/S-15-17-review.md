# Review of S-15, S-16 and S-17 (skeptic, 2026-12-26)

US ROM only, 4 MB unless noted, empty save. VI = video frame from power-on. Count = 46.875 MHz.
All plays are controller input from power-on, but in **changed research emulators**. No console was used.

## Verdict in short
- **The runs are real inside the model.** I replayed runs 1, 3, 4, 5 and 6 with my own player, and they reach the credits at the frames claimed. Stereo controls are clean.
- **Run 3 also works in a sound unit I wrote myself** from the Accu64 numbers, with the CPU freeze of stock ares switched back on (the reviewed builds switch it off and do not say so).
- **The model was not fitted to our runs.** Its constants match the published console numbers.
- **The "central phase" is not special.** S-16 says the phase after a cold power-on is a fixed number, known to 30 Count. That is refuted: 5 ppm between the two crystals moves it by hundreds of Count. The "9 of 9 phases near the centre" therefore says little about a console.
- **Better summary for run 3:** 9 of 15 evenly spread phases, and 8 of 11 crystal offsets from -30 to +30 ppm. These are model results, not a console success rate.
- **Run 3 writes nothing in stock ares settings** (rr: `runs/final/cm/pkg_rr.txt`; ii: `runs/cs/full/fast2.ii.txt`; neither replayed by me). Its L4 must always carry the words "changed research core".

## How I checked
| Item | Where |
|---|---|
| Own player, ctypes only (no n64.py, cm_play.py or con_play.py). It sets knobs before the first frame, then only sends input | `verify/cv_play.py` |
| Own build: ares v148 with observation hooks, my own sound unit, no undefined RSP words, stock CPU freeze and stock SI | `verify/cv_ares/patch.py`, `external/cv_src`, `external/n64headless_cv` |
| Job list, scheduler, summary | `verify/cv_jobs.py`, `cv_sched.py`, `cv_sum.py`; logs `runs/cv_review/play/` |
| Phase against crystal offset | `verify/cv_phase.py`, `runs/cv_review/phase.jsonl`, logs `runs/cv_review/boot/` |
| Source comparison, input files, counts | `verify/cv_misc.py`, `cv_static.py`, `runs/cv_review/cm_vs_ares.diff` |
| Accu64 pages, read on the web | `docs/qualification/ai.md`, `docs/ai.md`, `src/ai/ai.c` in github.com/rcombs/Accu64 |

The web pages reached me through a summarising reader, so I checked numbers, not wording.

## S-15
| Claim | Verdict | Why |
|---|---|---|
| SM64 writes DACRATE 1520 | **confirmed** | My build logged the stores of the real ROM: 1520, then BITRATE 15 (`runs/cv_review/cv_boot.txt`) |
| Divider 1522 | **confirmed** (L1) | AIS2 lists period 1522 ticks at 1520, 1010 at 1008, 2002 at 2000. The formula itself is our fit; it is not in `ai.c` |
| Length is "the exact length rounded up", last 8 bytes visible until finished | **weakened** | Steps of 8 and never 0 while busy are measured. But the unit fetches up to two beats ahead, so the value counts bytes not yet fetched. S-16 replaces this rule |
| ii8 is wrong, all of 400 to 411 fail | **confirmed** | Reports compared again: ii8 470, ii with knob 4 482 passes; the 12 rows change as stated |
| Replay table (con12, con28) | **confirmed** | Table below. The old ii8 column was not replayed |

| Run | con12 | con28 | Other |
|---|---|---|---|
| rf_3 | freezes | freezes | knob 4 freezes, rr with 13 freezes |
| rf_4 | credits, 11596 / 11602 / 13084 | freezes | |
| ac_2 | no write | credits, 11608 / 11614 / 13096 | |
| stagesel_direct_1 | no menu | freezes | |

## S-16
| Claim | Verdict | Why |
|---|---|---|
| con12 is wrong, start from idle takes two beats | **confirmed** | AIF1 and AIF2 on the console show LEN-8 and LEN-16 within 73 Count. Stored con12 packets are about 5,900 Count late (`cm_afp.py` rerun). So a measurement does settle con12 against con28 |
| con28 has the right shape but wrong opening and phase | **confirmed** | Stored packets decoded again: first read 112 where the console reads 128; AIF1, AFD1 parameter 7 and AWO1 parameter 9 fail |
| `cm` follows the console numbers | **confirmed as consistency** | I reran AFD1 parameter 7 and AFP1: packets identical to the stored ones. The other packets were only decoded again. AIG1 and AOC1 still fail |
| Not fitted to our runs | **confirmed** | Constants trace to AWO1, AFD1, AIF and AIS2. The library was built at 10:42, before its first game replay and before S-17's hits |
| Wrap choice for BITRATE 15 | **open, labelled correctly** | Accu64 does not state it. Run 3 works with both choices |
| "Phase after a cold power-on is a fixed number, not luck" | **refuted (L2)** | See the next section |
| SM64 programs the sound clock "once" | **refuted, harmless** | Four times by VI 900, same values. ART1 shows equal rewrites do not shift the clock |
| 484 to 499 passes, none lost | **confirmed from the stored reports** | `cm_diff.py` rerun. I did not rerun the suite |
| No acting undefined word in our derails | **untested** | I only read the stored logs. Run 3 finishes in my build, which has none of these words |
| No library run works at `cm 0`; rf_4 and ac_2 at some phases | **confirmed where replayed** | rf_4 at 0, 30, 1435, 366, 733, 1099; ac_2 at 0, 30, 366, 733; rf_3, v3 and stagesel_direct_1 at 0. All as stated. The finer steps were not replayed |

**Missing from S-16:** `ax_src` and `cm_src` inherit two changes from the Accu64 build (`verify/accu_ares/patch.py`): the CPU no longer freezes on unmapped RCP addresses, and SI force-finish clears more flags. A game that hangs in stock ares could survive there. It did not matter for run 3: my build keeps both as in ares and logged 0 such accesses up to the credits.

### The phase is not fixed
The sound clock runs from the video crystal, the CPU from the other one. I set the two apart and measured the first BITRATE store against the last picture start, modulo one stereo frame (1465.5 Count):

| Video crystal, ppm | 0 | +5 | -5 | +10 | -10 | +20 | -20 | +30 | -30 |
|---|---|---|---|---|---|---|---|---|---|
| Phase, Count | 0 | 824 | 0 | 1012 | 1233 | 1308 | 1039 | 231 | 789 |

At 1 and 2 ppm it moved 0 or 10. S-14 quotes about 30 ppm for the video clock (secondhand). So the phase on a given console is unknown, may change with temperature, and `cm 0` deserves no extra weight.

## S-17
"Credits" = played to the credits by me. "Flags" = flags seen, stopped at VI 5400.

| Run | My plays | Result |
|---|---|---|
| 3 | cm 0, 30, 733, 1099, 1435 | credits, 11030 / 11036 / 12518 (two VI earlier at 733) |
| 3 | cm 8, 15, 23, 1443, 1450, 1458, cmg 0 | flags |
| 3 | cm 60, 100, 200, 300, 366, 550, 650 | no write, as claimed |
| 3 | own build, phase 0 | credits, 11030 / 11036 / 12518 |
| 4 | cm 60; cm 0 with +1 clock per cartridge DMA | credits |
| 4 | cm 200, 550 | flags |
| 4 | cm 100, 300, 366, 650 | no write, as claimed (650 freezes) |
| 5 | cm 366, con12 | credits |
| 5 | cm 0, 100, 650 | flags |
| 5 | cm 60 (new) | flags |
| 5 | cm 300 | no write, as claimed |
| 5 | cm 200, 550 (new) | no write |
| 6 | con12, con28 | credits, 11028 / 11034 and 11030 / 11036 |
| 6 | cm 0 | no write, as claimed |
| 1 | cm 0, con12 | credits, 11596 / 11602 and 11594 / 11600 |
| 1 | con28, ii8, cmg 0, cm 30, 366, 733, 1099 | flags |
| 1 | cm 1435 | freezes, as claimed |
| Published US movie | cm 0 | Grand Star 15866, as claimed |
| Stereo controls 1, 3, 4, 5, 6 | setting read back as stereo | flags stay 0. Number 3 was watched 2,200 VI past the last input, no Grand Star; the others to VI 5400 |

So runs 3, 4 and 5 together cover all phases S-17 lists except 300, as claimed. That needs the right file for a phase nobody knows beforehand.

**Input only?** Yes for the final files. `cm_play.py` blocks writes, states and hooks, and my player has none. The files hold only controller polls, with no impossible buttons. The search itself used states (L2), as S-17 says.

**Run 3 in my own build, small changes** (flags seen by VI 5400):
| Change | Result |
|---|---|
| Other countdown wrap; opening beats 22 Count later; phase 711; phase 755 | works, 4 of 4 |
| 8 MB instead of 4 MB (S-17 had not tested this) | works |
| Video crystal -30, -15, -10, -5, +10, +15, +30 ppm | works |
| Video crystal -20, +5, +20 ppm | **no write** |
| +1 or +2 clocks per cartridge DMA | works |
| +5 clocks per cartridge DMA | **no write** |

Run 4 at phase 60 works in `cm` and **writes nothing in my build**. Run 5 at 366 works in both. With +1 clock per cartridge DMA run 3 fails in `cm` but works in mine. The two sound units follow the same console numbers and differ by roughly 16 Count in when a length step becomes visible. So single cells of the S-17 table are not facts about a console.

**Corrections S-17 needs**
1. "17 of 24 phases" counts nine neighbours around 0. On an even grid (0, 100, 200, 300, 366, 450, 550, 650, 733, 850, 950, 1099, 1200, 1300, 1400) run 3 works at **9 of 15** (S-17's own logs).
2. Menu head 1.14 keeps buffer 0 in **11 of 13** surveyed phases, not 11 of 12. Phase 60 was surveyed too and fails (`runs/cs/heads.cm60.0.jsonl`).
3. Runs 3, 4 and 5 come from hits whose picture is `2e1627e4` (drawn as `88c8ba59`), not `ef9bb79a` itself (`runs/cs/hits.72.jsonl`). I did not find a log that shows it belongs to that group.
4. "Best console model" should not be read as "likely on a console". CPU, RDRAM and RSP timing are not console exact, and run 3 turns on differences of that size.

## Levels
| Item | Right label |
|---|---|
| Runs 1 and 3 to 6 | L4 in a changed research core, one emulator family. Not L5: my build shares CPU, RSP and RDP with theirs |
| "Works on a console", "likely on a console" | L0, no evidence yet |
| Sound facts from Accu64 | L1 for us |
| 80 s before the published US movie | holds in `cm 0` only (4,830 VI). Not a comparison with 4:18.983 |

S-16 calls the same kind of play "not L4 proofs" and S-17 calls it L4. Use one wording in both.

## Not checked
AIG1 and AOC1 failures, the full Accu64 suite, the finer phase steps of rf_4 and ac_2, run 2, the search counts (28 predicted, 9 failed), the idle-poll logs beyond reading them, a second emulator family, a console.

## Slips of my own
During my short boot tests (about 2:54 to 3:00 PM) 7 emulators ran instead of the allowed 6. My build starts the clock at the BITRATE store, so it is only valid for programs that write DACRATE first, as SM64 does; its AWO1 parameter 9 output is meaningless for that reason.
