---
id: N-05
title: Sound-driven derailed tasks scored against a pool of junk-tolerant targets
level: L1 (offline model checked against ares; price only, no useful write in the real game)
version: us
status: open (price a little under 25 bits, no hit from input)
---
# N-05 Sound pool

Work of 2026-12-25, 15:10 to about 16:05. Scripts `scripts/pool/`, logs `runs/pool/`. US ROM only.

## Claim
After an input-only trigger survives its first derailed audio task, later derailed tasks are driven by sound data (reverb ring, sample DMA
slots, note buffers). Counted over ALL their writes and against a pool of junk-tolerant targets, one trigger may reach a useful write within 25 bits.
## Disproved if
The pooled cost per surviving trigger, less what the player really controls, is above 25 bits.
## Budget
About 60 minutes, at most 5 processes.

## What was forced
Captures, donors and `vary.py` start from save states of replayed input. The offline runs replace sound memory and note samples by hand.
Nothing here writes RAM in the game. An offline hit is NOT evidence that input can produce it.

## Model and its check against ares
`rsp_pool.hpp` runs the real audio microcode, with reserved opcodes as in ares, and goes on through the list-end read using picture rows from the dumps.
Compared DMA for DMA with ares:

| Captures | Same |
|---|---|
| `runs/imm_tasks` plus `runs/pool/cap` (`check_fast.txt`) | 108 of 110 |
| `runs/pool/cap2` (`check_cap2.txt`) | 68 of 69 |

2 of the 3 differences follow a 112 or 176 row read just before; a DMA timing effect is a guess, not checked.

## Address distribution (offline)
C21-C23: 980,902 runs, 105 captured later tasks, 2,331 donor sound memories (`dens_C.txt`). "Clean" = ends at BREAK with at most 0x4000 stray bytes below 4 MB.
- 83,891 clean single writes at 0x8000 and up. 61,854 of them go to 132 hot addresses (0x1962d0, 0x2183d8, 0xe5e0, 0x1b62d8, 0x135250 ...), which look
  fixed by the task and not by the sound. Several also occur in real runs.
- 22,037 others (0.0225 per run) are spread over all 64 banks, both parities, low half crowded near 0x0000 and 0xf800-0xffff. About half are sound only,
  half come after a list-end (picture) read. Data is not all zero in 95 %.
- No direct hit on any pool target in the A, B or C runs (about 1.2 million runs).

## Price
Estimates: (bank share) x (density of the low half within 0x800 of the target), assumed independent.

| Bits per later derailed task | 105 tasks | Only tasks of triggers that survived |
|---|---|---|
| Debug byte 0x32D58C, 4 start slots | 24.0 | 26.6 |
| same, with cache loss (5 of 40 survive, `runs/tol/cache.txt`) | 27.0 | 29.6 |
| Save flags/stars 0x2076F0-718, 6 slots | 23.1 | 24.9 |
| Save number 0x32DDD8-DF0, 4 slots | 23.7 | 26.2 |
| Credits block 0x33B250, address only | 26.4 | 28.6 |
| Script word 0x0FA3CC, address only | 23.9 | 25.8 |
| **Pool of the junk-tolerant three** | **22.3** | **24.3** |

- "Address only" targets also need the right data. That is not priced, so they are not in the pool.
- The pool counts the debug byte with its cache loss.
- **The pool is under 25 bits only because of the save block and save number.** Those are progress (keys, stars), not an ending. The one target that opens something
  close to a finish, the debug byte (stage select, forced test L2), costs 27.0 to 29.6 bits per task, about 26 to 29 per outcome: above the 25-bit limit.
- Warp nodes are not priced. N-01 was still a draft without a target list (file time 14:45); the slots come from its forced-test logs.
- IMEM route: 10 % of the C runs load microcode from RDRAM, and 4,308 of 980,902 also end cleanly. With the source page made random (`code1.txt`, 414,488 runs,
  300 states): 28,651 clean, 1,942 with a write below 4 MB, 0 pool hits, nearly all in a few hot pages. Looks dead by price.

## Offline search with one real sound (`M1.map`, `M2.map`)
Sound sfx_7/03 (sample 0x65210), which feeds several real tasks, with start position (1800-4600) and rate (3.4-4.0) drawn at random, 4 captured tasks.
Those ranges were chosen from what real triggers showed (`match.txt`), but random points in them are not shown to be reachable.
- 1,313,609 runs: 3 hits, all on the save block, 0 on debug byte, save number, credits, script. 2 of the 3 did not end cleanly.
- The clean one: task all_18:9418, position 3527.19, rate 3.9115, writes 0x207710. 1 in 1.3 million is 20.3 bits, but one event leaves about 18 to 26 bits open.
- Its window is tiny (`n0`-`n2.map`): 1 hit in 8,424 runs within half a sample and 0.001 in rate; 0 in 8,696 over 55 samples at the same rate.
  The real task had position 2651 and the pitch at its limit (rate 3.990), so the hit was not seen at the real pitch.
- Not run in ares.

## What the player controls
- No smooth or predictable relation found. Moving the start by one sample keeps a sample-made address in 3 % of cases and lands within 0x800 in under 1 %
  (`sh1.shift`, 151 sets of 400 positions; only 6 sets had such addresses, so this rests on few tasks).
- Pitch (distance): of 8 tasks swept (`sweep.txt`), 6 were already at the pitch limit 0xfffe, so distance did nothing. One reacted, with plateaus and jumps.
- The sound feeding a task is often the same one: sfx_7/03, "okey dokey", "hoohoo", camera buzz (`match.txt`; several matches are weak).
- Buttons in the last 26 polls do change the outcome, but without a direction. That is a dice roll, not steering.

## Real game, buttons only (`vary.py`, unmodified ROM, real pictures, search from save states)
2 workers, 900 s each: 2,666 tries, 1,154 derails, 361 distinct outcomes (counted per worker), 614 later derailed tasks, 104 outcomes with a write in
0x8000-4 MB outside the audio heap, 39 distinct later addresses (16 even bank, 23 odd). 196 of 361 still ran 7 VIs after the derail. **0 pool hits.**
- 722 distinct outcomes per worker-hour, about 2,900 per hour with 4 workers (11.5 bits).
- 1.7 later tasks per outcome brings the pool to about 21.5 to 23.5 bits per distinct outcome, 22.5 to 24.5 if the game must also still be running.
  At that rate one expected hit takes roughly 2,000 to 8,000 hours on 4 workers.

Buttons on one trigger only, line 18 of `rsp_vc_all.jsonl`, the trigger of the clean offline hit (`vary18.*`, 4 workers, 330 s): 2,220 tries, 1,008 derails, 211 distinct outcomes
counted per worker (49 to 55 each, so at most that many different ones), 50 still running after 7 VIs, 44 with an in-range later write, **0 pool hits**.
- The outcomes nearly run out: about 50 per worker after 500 tries. With 195 known triggers that is roughly 10,000 outcomes (13 bits), 8 to 10 bits short of the pool price.
  New triggers from new movement would be needed; how many distinct ones exist was not measured.

## Next experiment
Force the clean offline hit in ares (same task, same samples, L2) and see whether the game lives on and the save change is kept. If it does, price a route that needs
that save change to finish. If no such route is faster than the known run, drop the save targets, and the pool is over 25 bits.

## Failures
- 5 of 60 tasks first differed from ares: a finished DMA must not change the pending address registers. Fixed.
- `cap.py` (CPU interpreter hook) changes timing: 10 of 17 "survivor" triggers stayed alive, and all 44 `cap2` replays hung. Survival is fragile.
- `sweep.py`/`smooth.py`: in two tasks the wrong resample was varied, so those say little.
- No hit was reproduced by input, so no power-on replay and no stereo control was run.

## Review
Skeptic, 2026-12-25. Own scripts `verify/pool_*`, logs `runs/pool_review/`. **Verdict: weakened.** "No useful write by input, open, L1" stands. The price table does not:
two of the three pool targets do not work with the writes this method makes. Nothing here is L3.

**Reproduced**
- Model against ares: `check.py` run again gives 108 of 110 and 94 of 95 (`cap2` now holds 95 tasks; the 69 above was a partial log). Some tasks are repeats of the same trigger.
- C runs recounted from the records: 980,902 runs, 83,891 pairs, 22,037 not hot. A new seed (4242, 97,777 runs) gives 0.0247 per run against 0.0225, pool 22.1 bits by the same formula.
- The clean offline hit comes back in the model (`pool_point.cpp`). 242 of 14,641 neighbouring points (position and rate within 60/65536) also hit and end.
- **The hit forced in ares (L2, RDRAM written, `pool_force18.py`)**: same DMAs as the model, save block at 0x207710 changed, game still running 1,200 VIs later, change kept.
  The edit replaces the note's volume mix, and is not neutral: with the natural samples it also saves a trigger that otherwise hangs. So survival is shown only for the edited task.
  This answers "Next experiment". The data gives 27 stars and **no key** (flags word stays 0).

**Errors**
1. **Write length was ignored.** 84 % of the non-hot writes are 0x20 bytes (`pool_recount.py`). The N-01 forced tests (`runs/tol/fine_vcutm.jsonl`, listed by `pool_slots.py`) show that
   0x20 bytes kill the game at every debug slot (34 of 34: `gResetTimer` 0x32D584 or `gShowDebugText` 0x32D598 is hit too) and at every save number slot 0x32DDD8-DF0
   (34 of 34: 0x32DDD8 or `gCurrLevelNum` 0x32DDF8). Only 8-byte (or 0x10) writes at 0x32D588 open the stage select. Usable slots fall from 4 to about 0.08.
   - Debug byte: about 29.7 bits, **32.7 with cache loss**, not 27.0 (survivor tasks about 35, not 29.6).
   - Save number: about 29.4 bits, and no progress from it was shown beyond what a junk file number happens to read. It should leave the pool.
   - What is left is the save block: 23.1 bits (all tasks), 24.9 (survivor tasks). A key or door bit comes with about half of such writes (10 of 24 in `runs/tol/door.txt`), so about 1 bit more.
2. **Outcomes are mostly repeats.** The 361 "distinct" outcomes differ in the DMA list but hold 75 different (trigger, task count, stray write) sets; the 211 of line 18 hold 14
   (`pool_dupes.py`). The "10,000 outcomes, 13 bits" of player control is therefore too high, by about 2 bits or more.
3. **"Still running after 7 VIs" is not survival.** Own search, 419 derails, 168 distinct: 80 run after 7 VIs, 50 after 120 (`pool_alive.py`).
4. **Save-state outcomes often do not come back from power-on.** 60 inputs replayed in fresh processes: all derail, 11 have the same DMAs (all from one trigger), 29 the same stray writes,
   and 6 of 16 keep their later in-range writes. A search hit has to pay for that, about 1.4 bits (few cases).
5. The product "bank x low half" is not independent: chi2/df 6.3 over 0x800 windows, 26 % of windows empty against 3 % expected. In 0x206F00-0x207F00 there is 1 write where it predicts about 7.
   29 % of the non-hot writes come from runs in which the model skipped a vector instruction. Treat every price as good to a few bits only.
6. IMEM route: every run was cut at 60,000 instructions, while a normal task needs 120,000 to 200,000. With 1,000,000 (`code_long`, 97,481 runs) clean runs with a write rise from 0.19 % to 1.04 %,
   still 0 pool hits and mostly page 0. "Dead by price" holds for random source pages; pages whose content the player shapes were not tested.

**Put together (estimate):** save block 23.1, less 0.8 for 1.7 tasks per outcome, plus 1.7 for 120 VIs, plus about 1 for a key bit: about 25 bits per outcome, 26 to 27 if it must also repeat from
power-on. That is at or above the 25-bit limit, and it buys keys or stars, not an ending. The only finish-type target with a
complete price, the debug byte, is above 30 bits. The credits block and script word have an address price only (26.4 and 23.9 bits); their data is still unpriced.

**Not checked:** stereo control, a second core, the 5 of 40 cache figure (small sample, normal tasks), warp nodes.
