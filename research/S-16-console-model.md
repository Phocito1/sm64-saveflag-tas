---
id: S-16
title: A sound model for our emulator built from console measurements
level: L1 for the console facts (Accu64's published two-boot measurements), L2 for the emulator comparisons (a changed research core)
version: us
status: questions 1 and 2 answered; run table done
time_saved_estimate: none (it decides which runs are worth anything)
---

> **Correction after review (2026-12-26, [review](reviews/S-15-17-review.md)):** the statement that the sound clock's phase after a cold power-on is a fixed number is **refuted**. 5 ppm between the two crystals moves it by hundreds of Count, so `cm 0` is not special and nine phases near it are no measure of robustness. Use the even grid of 15 phases and `verify/mine_crystal.py`. Also not said below: this build no longer freezes the CPU on unmapped addresses (inherited from `verify/accu_ares/patch.py`). console_run_3 does not depend on that.

# S-16 Console sound model
## Short answer
- **con12 is wrong. con28 has the right shape, but its sample clock has an arbitrary phase.** Use the new model `cm` instead.
- On a console, playback that starts from idle takes **two 8-byte beats at once** (measured). After that the length drops 8 bytes every second stereo frame, on a sample clock that **never stops or restarts** (measured).
- That clock starts when the game first programs the DAC, so after a cold power-on its phase is a fixed number, not luck.
- What a console does in one single run is still not certain: our CPU, RDRAM and RSP timing are not console exact. A run that only works at one phase is weak. Test the variants below.

## How to use this build
Library `external/n64headless_cm/libn64.dll` (SHA-256 0D3E8EFC...ADC06), source `external/cm_src`, recipe `verify/cm_ares/patch.py` and `build.sh`. **Research core: a changed emulator, both interpreters only (recompiler off).**

Play a file from power-on, writes and states blocked:
```
external\venv\Scripts\python.exe scripts\cm_play.py <movie.json> <log.txt> cm [phase shift]
```
From another script, before the first frame:
```
import n64, cm_play
n64.DLL = n64.ROOT / "external/n64headless_cm/libn64.dll"
m = n64.N64(recompiler=False); cm_play.setup(m, "cm", 0)
```
(import `rsp_vk` before setting `n64.DLL`, because it sets that name too.) Knobs: 3 = 32 (the model, not summed with others), 4 = phase shift in Count, 5 = 5 (measured RSP words and BREAK rule).
The new sound state is part of save states. Do not load states made by another build.

**Which variants a hit should survive**
| Run | Why |
|---|---|
| `cm 0` | best model, cold power-on |
| `cm 30`, `cm 1435`, better also 8, 15, 23, 1443, 1450, 1458 | up to 30 Count later or earlier: the measuring error of the phase |
| `cm 733` | other half of a frame: this parity is measured for BITRATE 6 only, the game uses 15 |
| `cm 366`, `cm 1099` | the sound clock was already running, for example after a flash cartridge menu |
| `cmg 0` | the undefined RSP words also act with other register numbers (guess) |

A frame is 1465.5 Count, so shifts wrap there.

## What the console does, and what we chose
Source: Accu64 `docs/qualification/ai.md`, `docs/ai.md`, `src/ai/` (github.com/rcombs/Accu64, read on the web 2026-12-26). All on NTSC consoles, two or more cold boots each. Count = 46.875 MHz.

| Point | Console | Kind | In `cm` |
|---|---|---|---|
| First read after a start from idle | full length, read closes at +15 to +17 Count | measured (AIF1, AIF2) | full length for 20 Count |
| First and second beat | LEN-8 between +8 and +29, LEN-16 between +26 and +42 without CPU load; up to +61 and +73 when the store is near a scanline start | measured (AOC1, AIF2) | +20 and +34; the scanline effect is left out |
| Next beat, LEN-24 | at the second frame edge after the store: 32 bytes are gone after 4,436 to 5,898 Count | measured (ART1) | two-beat buffer, refilled when one beat is free |
| Speed | divider (DACRATE + 2) & ~1 = 1522 at 1520, 2 countdown wraps per frame | measured (AIS2, 416, 421, 1574) | same, remainder carried |
| Clock across restarts and equal rewrites | keeps running, no shift | measured (ART1, AFD1) | same |
| When the clock starts | when DACRATE **and** BITRATE are both written, +0.4 to +11 Count | measured (AWO1) | +3 Count |
| Place of the beat | after a countdown wrap by +190 to +280 Count (BITRATE 6), +465 to +585 (BITRATE 15) | measured (AFD1) | 64 x (BITRATE + 1) divider ticks after the wrap (216 or 493 Count) + 20 Count |
| Which of the two wraps in a frame | the first, third, ... after programming | **derived** from AWO1's six raw brackets and its schedule, BITRATE 6. For BITRATE 15 **inferred** | same |
| Promotion of the queued buffer | when the last beat of the old one is taken; new length is full; MI.AI rises then; no interrupt at the end | measured (AFP1, 400-411) | same |
| AI_LENGTH | multiple of 8, never 0 while busy | measured (400-411, 420) | same |
| Zero-length store | raises MI.AI and leaves at once, also with DMA off | measured (418, 419) | same |
| New buffer while the last samples of the old one still play | not measured | **guess** | only the free part of the two-beat buffer is filled |

SM64 writes DACRATE 1520, then BITRATE 15, once (`external/sm64/lib/src/osAiSetFrequency.c`), so BITRATE 15 is the case that matters.

## Why con12 and ii8 fall and con28 is not enough
The same Accu64 tests in the old settings (`runs/cm/scope_con12_*`, `scope_con28_*`, `scope_ii8_*`; `scripts/cm_afp.py`, `scripts/cm_decode.py`):

| Test | Console | `cm` | con28 | con12 | ii8 |
|---|---|---|---|---|---|
| AFP1: admission to first promotion, Count | 766,467 to 768,180 | 766,463 to 768,242 | 766,379 to 767,377 | 772,318 to 773,219 | 771,579 to 773,004 |
| AFP1 verdict | pass | pass | pass | fail | fail |
| AIF1 (opening beats) | pass | pass | fail | fail | fail |
| AFD1 parameter 7 (BITRATE 15 phase) | pass | pass | fail | fail | fail |
| AWO1 parameter 9: LEN-24 after the store, Count | 2,179 to 2,210 | 2,185 to 2,212 | 2,680 to 2,707 | 8,545 to 8,572 | 6,370 to 6,397 |

- con12 is about 5,900 Count (four stereo frames) late after every start from idle.
- con28 gets the two early beats right, but takes them in no time (first read 112 of 128, console 128) and its beats fall at a phase the console does not have.

## Check against Accu64
The on-demand tests were started with Accu64's own cold selector (16 bytes at the end of a private ROM copy, `scripts/cm_scope.py`). Packets: `runs/cm/scope_*.bin`, results `runs/cm/scopes.jsonl`, decoder `scripts/cm_decode.py`.

| Test | `cm` |
|---|---|
| AFD1 (419, parameters 3 to 8): first programming, LEN steps | 6 of 6 pass |
| AWO1 (419, 9 to E): write order | 6 of 6 pass |
| AFP1 (1402): FIFO phase and promotion times | pass |
| AIF1, AIF2 (1402, 2 and 3): opening beats | pass |
| ART1 (1402, 5): restart | pass |
| AIG1 (1402, 1): with RDP drawing | **fails**, flag 10000 |
| AOC1 (1402, 6): CPU load against the opening beat | **fails**, flag 140, stops at the first rows |

AWO1 raw numbers, Count from the store. These were not used by the test's own verdict:
| Parameter | Console LEN-24 | `cm` LEN-24 | Console LEN-32 | `cm` LEN-32 |
|---|---|---|---|---|
| 9, C | 2179 to 2210 | 2185 to 2212 | 5105 to 5136 | 5117 to 5144 |
| A | 2248 to 2296 | 2267 to 2294 | 5191 to 5223 | 5199 to 5226 |
| B | 2558 to 2591 | 2564 to 2591 | 5486 to 5533 | 5496 to 5523 |
| D (rate 1008) | 1851 to 1899 | 1871 to 1899 | 3811 to 3843 | 3813 to 3841 |
| E (rate 1008) | 1282 to 1313 | 1293 to 1321 | 3227 to 3258 | 3235 to 3263 |

All overlap. The delay of 20 Count was set from these console numbers, not from our runs, so this table shows consistency, not an independent proof.
The 1402 tests need one more change, used for them only: ares leaves `DPC_STATUS` bit 6 set after a finished list, and the tests then refuse to start (knob 7).

## Undefined RSP instructions (question 2)
Built into the interpreter as knob 5, from Accu64 `docs/rsp.md`, `docs/qualification/rsp-execution.md` and `src/rsp/rsp.c`:
- COP1 words with selector 4, 5, 12 or 13, and COP0 selector 5, write `SP_MEM_ADDR` (rd 0 or 16 measured; other rd values are a guess, model `cmg`).
- Stores 2A, 2C, 2D, 2E, 2F act as SW, SB, SH, SW, SW (measured).
- A BREAK directly after an SP status write still uses the old interrupt setting (measured).
- Not built: the COP1 form takes a stale register value when the register was written by the instruction just before.

Full Accu64 suite, 8 MB (`runs/cm/s_cm.txt`, compared with `scripts/cm_diff.py`): **484 passes become 499, none lost**, against both con12 and con28. The 15 new ones are 204, 206, 210, 211, 216, 217, 219 to 224, 233, 264 and 265. The rows of 422, 423 and 1402 (as the suite runs it) still fail.

**Do our derailed sound tasks execute such words? No, in every replay logged.** The players log each undefined word that is executed (`runs/cm/e_*.txt`, `p*_*.txt`). rf4 and ac2 execute none at all, stagesel_direct_1 none in `cm` and 30 in con12, rf3 0 to 41, v3 8 or more (at phase 366 the log hit its cap of 4 million). None of them is one of the acting forms above. Models `cm`, `cmg` and `cmn` gave the same outcome for all five runs tested.
Still unknown: rf3 and v3 do execute other undefined words (major opcodes 14, 18, 3F, COP0 selector 8, major 1 with register field 0). The Accu64 pages we read give no console result for those; our core ignores them.

## Library runs in this model
Power-on, controller input only, US ROM, changed research emulator, so these are not L4 proofs. Table maker: `scripts/cm_table.py`. Most replays were stopped at video frame 5700, after the glitch (frames 4984 to 5019).

| Run | cm 0 (best) | +30 | -30 (1435) | 366 | 733 | 1099 |
|---|---|---|---|---|---|---|
| saveflag_rf4 | no write | **works** | **works** | freezes | freezes | freezes |
| saveflag_ac2 | no write | freezes | no write | **works** | **works** | no write |
| saveflag_rf3 | freezes | freezes | freezes | freezes | freezes | freezes |
| saveflag_v3 | freezes | freezes | freezes | freezes | freezes | freezes |
| stagesel_direct_1 | freezes | freezes | freezes | freezes | freezes | freezes |
| stagesel_run_1, stagesel_run_1_theend | freezes | same input as stagesel_direct_1 through the glitch, not repeated | | | | |

"Works" = the save flag word becomes 4a17278e. Two were played to the end: rf4 at +30 (`p_saveflag_rf4_cm_30.txt`) and ac2 at 366 (`p_saveflag_ac2_cm_366.txt`) get the star and reach the credits. "No write" = the game goes on without the effect. "Freezes" = the game stops reading the controller.

Finer steps inside the measuring error of the phase:
| Shift | -30 | -22 | -15 | -7 | 0 | 8 | 15 | 23 | 30 |
|---|---|---|---|---|---|---|---|---|---|
| rf4 | works | works | freezes | no write | no write | no write | freezes | works | works |
| ac2 | no write | no write | no write | no write | no write | no write | no write | no write | freezes |

- **No library run works in the best model at its central phase.** rf4 works at 4 of 9 phases inside the measuring error, ac2 at 0 of 9.
- 4 of 9 is not a success rate for a console. It shows that the result turns on about 7 Count (0.15 microseconds), which is finer than our CPU, RDRAM and RSP timing can be trusted.
- So a useful new run needs an effect that survives all shifts in the table, not one that hits a single phase.

## What stays open
| Point | State |
|---|---|
| Phase within about 30 Count | limit of the published brackets |
| Which wrap in a frame for BITRATE 15 | inferred from BITRATE 6; test 733 |
| Sound clock already running after a flash cartridge menu | phase unknown; test several shifts |
| New buffer while the last samples play out | guess, not measured |
| Opening beats near a scanline start (up to 44 Count later) | measured, not built in |
| Sound interrupt reaches the CPU about 21 instruction slots after the store on a console, 1 in ares | tests 422 and 423 fail, not fixed |
| AIG1 and AOC1 | fail, cause not traced |
| General CPU, RDRAM and RSP timing | 21 of 43 timing rows of Accu64 in range (`accu_report.py`) |
| COP1 form with a register written just before | stale value on a console, not built |

## Failures and corrections on the way
- The first build placed the beats 32 instead of 64 divider ticks per bit clock after the wrap; AFD1 failed 6 of 6. Fixed from the console numbers for STATUS bit 19 and AFD1.
- The 1402 tests first refused to start in every model (BAD_DEVICE): the `DPC_STATUS` bit named above, not sound.
- Two replays seemed hung. The game had frozen while the sound thread kept counting. The player now reports that.
- No independent review was done. Everything here comes from one emulator family (ares).
