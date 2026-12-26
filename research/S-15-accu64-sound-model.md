---
id: S-15
title: What console measurements say about our emulator settings
level: L1 for the console (Accu64's stored measurements), L5-style check of our cores against them; no console of our own
version: us
status: measured. Which start-up detail is right (con12 or con28) is open, see S-16. Not reviewed yet
time_saved_estimate: none (it decides which runs are worth anything)
---
# S-15 Accu64 against our settings
Test ROM: Accu64 (Ridley Combs, MIT), `accu64-rom.zip` from the project's own nightly link, 2,794,957 bytes, SHA-256 BA408666...D49, build `45f7d15`. Downloaded 2026-12-26.
It is homebrew, contains no game, and carries ranges measured on a real N64. Our result says how close our emulator is to **those measurements**, not to every console.

## Claim
One of our settings (rr, ii, ii8) treats sound as a console does.
## Disproved if
Each of them fails a sound test that the console passes. **That happened. The claim is false for all three.**

## Result (1,719 tests, 8 MB, `scripts/accu_score.py`, `scripts/accu_report.py`, reports `runs/accu/s_*.txt`)
| Setting | Pass | Fail | Skipped | AI length tests 400-411 | Speed tests 421, 1574 |
|---|---|---|---|---|---|
| rr (ares v148 as shipped) | 461 | 557 | 701 | pass | **fail** |
| ii | 481 | 537 | 701 | pass | **fail** |
| ii8 (our old "best console model") | 470 | 548 | 701 | **fail, all 12** | **fail** |
| ii + round up (knob 4) | 482 | 536 | 701 | pass | **fail** |
| **ii + round up + console speed (knob 12, "con12")** | **484** | 534 | 701 | pass | pass |
| con12 + early beats (knob 28) | 484 | 534 | 701 | pass | pass |
| rr with knob 13 | 459 | 559 | 701 | fails 401, 404-407 | pass |

A score image we were shown gives 463 passed and 989 failed for ares v148 (older or differently counted Accu64, source not known to us). Ours is 461 passed with a newer build, and "4 timings in range" matches too, so the bench measures about the same thing.
Going from ii to con12 changes three tests (416, 421, 1574), all from fail to pass. A repeat of ii8 differed in 3 rows (2220-2222, unrelated).

## The two errors
1. **Length of the last beat.** AI_LENGTH counts in steps of 8 bytes on a console, and the last 8 bytes stay visible until they are finished. So the value is the exact length rounded **up**. ii8 rounded down: 8 bytes too low about half the time, and 0 while sound still plays (failure code 2 in `src/ai/ai.c`, `final_beat`).
2. **Playback speed.** The divider only makes even steps: DACRATE 1520 and 1521 play at the same speed. One stereo frame lasts 1465.25 to 1465.75 Count at 1520 (test 1574). That fits a divider of (DACRATE + 2) & ~1 = 1522. ares uses 1521 and rounds to whole Hz and whole clocks: 1464.5 Count.
   **SM64 uses exactly 1520**: `osAiSetFrequency(32000)` gives 48681812/32000 + 0.5 = 1521, minus 1 (`lib/src/osAiSetFrequency.c`). So sound runs about 0.07 % slower on a console than in all our emulators.
   S-14's clock uses 1521 without rounding. It needs 1522.

Why it matters: the game reads this length every sound frame and picks its next buffer size from it, in steps of 16 samples (`external.c:726`, `:758`). The size decides where the command list ends, and that decides which row of the picture the glitch reads.

## Still wrong in every setting
- **Undefined RSP instructions that do something on a console and nothing in ares.** COP1 words can write the DMA address (tests 210, 211, 216, 217, 219-224), and opcodes 2A, 2C-2F act as stores (233). A derailed list can run such words. S-14 traces reserved opcodes; compare its trace with this list.
- Long RSP DMA: the CPU sees it advance on a console, not in ares (277, 278). Many DMA timing tests fail.
- BREAK next to a status write (204, 206, 264, 265), IMEM changing under the running program (282-284, 387, 388).
- Two sound admission tests (422, 423): CPU interrupt timing, about 40 of a small range.
- Skipped tests are unknown, not passed. 420 (sound across CPU load) is one of them.

## Changes needed to run it (research builds only, never for a run)
`verify/accu_ares/patch.py`: ares leaves SI "busy" set for ever after a forced write end (also in ares master on 2026-12-26), and stops on unmapped addresses. Accu64's `docs/emulators.md` advises leaving out 1243, 1265, 1266, 1282 and 1283 for ares; they are left out of every score here.
`verify/ax_ares/patch.py`: the corrected sound clock (knob 4, 8, 16). Library `external/n64headless_ax/libn64.dll`.

## Stored runs in the corrected model
`scripts/con_play.py`, writes and states blocked, logs `runs/snd/`.
| Run | con12 | con28 | Old ii8 |
|---|---|---|---|
| rf_3 (3:04) | freezes at the glitch | freezes | credits (control, equal to before) |
| rf_4 (3:14) | **credits: last input 11596, Grand Star 11602, credits 13084** | freezes | credits |
| ac_2 (3:14) | no write, game goes on | **credits: last input 11608, Grand Star 11614, credits 13096** | fails |
| stage select, direct (1:27) | no menu | freezes | no menu |

One replay each, L4 in a research build. rf_3 also freezes with knob 4 alone and in rr with knob 13.
The S-12 reviewer found the same for rounding up with a separate build: rf_3 stops, rf_4 finishes 2 of 2.

## Next
1. con12 or con28? Accu64's notes say up to two beats are taken early at a start from idle, which favours con28 (L1). Tests 1402 and 419 can settle it (S-16).
2. Search for one input that survives both (S-17).
3. Put the undefined RSP instructions into a research build and see if our runs touch them (S-16).
