---
id: N-01
title: Tolerant targets - memory where almost any junk is progress
level: L2 (effect of forced writes). The input-only write is L0, no hit
version: us
status: open, no hit in the budget
---
# N-01 Tolerant targets (track 1)

2026-12-25. ROM: US only. Engine: headless ares v148, unmodified ROM, empty EEPROM; real pictures with the Vulkan RDP build.
Polls = controller reads (30/s). VI = video frames (about 60/s). Scripts `scripts/tol_*.py`, logs `runs/tol/`. No skeptic check yet.

## Claim
Instead of steering the derailed audio RSP to one exact 8-byte payload (about 41 bits), pool every place in RDRAM where nearly any junk gives large
progress, and see whether natural, input-only derails can reach the pool.
**Disproved if** the pooled chance per surviving trigger is below about 2^-30, or (if above) there is no hit in the search budget.
**Budget:** about 40 minutes of background search, at most 4 processes, after the forced target tests.

## Answer
- One target is really tolerant: **the save flags and stars of file A** (0x80207700 block). Any junk there is harmless, most junk contains the upstairs
  key, and the CPU cache does not lose the write. Four start addresses of the natural 0x20-byte write cover the key byte.
- **No natural derail wrote there**: 0 of 3103 real derails. The second disproof condition (no hit in the budget) is met for this search. The first is
  not: the estimate is about 2^-21 per derail before key bit and survival, about 2^-25 after both.
- The offline model found one natural picture whose write would start at exactly 0x80207700, but with another sound state than the one it came with.
  A 10-minute attempt to steer the sound there failed (0 of 1113 derails reached the needed list end).

## Prior art
- Headset pan overrun: StevenNL2000, rcombs (`prior-art.md`). `gDebugLevelSelect` as target: H-0006.
- **Save flags as target: `N-03-state-machine.md` (another track, same day) found it independently** and also measured Exit Course, lobby, door.
  This file adds the tolerance per start address, the cache test, and the probability from natural derails.
- Two web searches and `prior-art.md`: nothing found on corrupting save flags or `gCurrSaveFileNum` in RAM as a route. Not proof that it is new.

## 1. Forced target tests (L2) `tol_lib.py`, `tol_fine.py`, `tol_bisect.py`
Junk (random or picture bytes) through the uncached alias, 260 VIs watched, control unchanged. "Dead" = game timer stops.
State vcutm (poll 2255), 8 fills per row: `runs/tol/fine_vcutm.jsonl`.

| Start | Length | Dead | Result |
|---|---|---|---|
| 0x2076F0 | 0x20 | 0/8 | key 1 8/8, key 2 5/8, 8 stars 8/8 |
| 0x2076F8 | 0x20 | 0/8 | key 1 7/8, key 2 5/8, 30 stars 8/8 |
| 0x207700 | 0x20 | 0/8 | key 1 6/8, key 2 5/8, 50 stars 7/8 |
| 0x207708 | 0x20 | 0/8 | key 1 8/8, key 2 6/8, 50 stars 7/8 |
| 0x207710, 0x207718 | 0x20 | 0/16 | stars only (30 stars 7/8 at 0x207710) |
| 0x32D588 `gDebugLevelSelect` | 8 | 0/8 | stage select 8/8 |
| 0x32D588 | 0x20 | **8/8** | dies at the level change |
| 0x32DDF0 `gCurrSaveFileNum` | 8 | 2/8 | 30 stars 3/8, key 1 1/8 |
| 0x32DDD8 to 0x32DDE8 | 0x20 | 8/8 | nothing |

- Same save-block starts in state moat (poll 2445), 4 fills each: 0 dead, key 2 in 2 to 4 of 4 (`fine_moat.jsonl`).
- Correction to the first idea: the stage select byte is **not** tolerant to the natural 0x20-byte write. Junk in the word 0x32D598 (`gShowDebugText`,
  `main.c:59`) is enough to kill at the level change (`bisect.txt`). In the current-level block the words 0x32DDD8 and 0x32DDF8 kill.
- `gCurrSaveFileNum` junk makes the game use other memory as the save file. Tolerant for writes of 8 bytes or less only.
- Mario action 0x1909 (grand star cutscene) forced outside Bowser 3, three states: no credits in 1800 VIs.
- **Door check** (`tol_door.py`, `door.txt`): 0x20 junk bytes at poll 5200 of the baseline, then the movie's own input. All 10 of 24 fills with bit 5 or 7 set in
  the flags reached the upper floor, all 14 without did not. Controls: untouched yes, flags cleared no. No death. For uniform bytes the chance is 0.75.
- **Random sweep** (`tol_sweep.py random`, seed 21, vcutm): 1132 writes of 8 or 0x20 bytes over 0 to 0x390000. 74 dead, 0 live runs with progress.
  One dead run (0x07E850) showed keys and stars before it died; not followed. The dense sweep of 0x32D560 to 0x330180 (707 writes) was stopped early:
  no confirmed target. Its CREDITS rows at 0x32DDC0 are false (detector since fixed).

## 2. CPU cache (L2) `tol_cache.py`, `cache.txt`
Junk written while the RSP is in the last tenth of the audio list, 40 trials each, checked 3 video frames later.

| Target | Line resident | Dirty | Write survives |
|---|---|---|---|
| `gDebugLevelSelect` 0x32D58C | 35 | 35 | **5/40** |
| save flags 0x207708 | 0 | 0 | 40/40 |
| course stars 0x207710 | 0 | 0 | 40/40 |
| `gCurrSaveFileNum` 0x32DDF4 | 26 | 0 | 40/40 |
| `sDelayedWarpOp` 0x33B250 | 0 | 0 | 40/40 |

This confirms H-0006's worry with a number: the stage select byte loses about 7 of 8 writes. ares cache model only, VCUtM from poll 2250 only.

## 3. What natural derails write
- `tol_natural.py`: 147 of about 245 known triggers replayed from power-on (stopped early, resumable). All derail. Survivors were listed first, so no rate.
- `tol_farm.py`: holding R from a different poll fixes the camera elsewhere and gives a new picture. 835 stored pictures, 565 distinct (seeds repeat each other's)
  against 34 from 195 earlier triggers.
- Real writes with start in 0x200000 to 0x20FFFF: 4 of 3103 derails (0x20ED18, 0x20F7D8 twice, 0x201E58 with 8 bytes). None in the pool.
- Even banks such as 0x20 are only reached by handlers whose address comes from RSP vector registers, so it depends on the sound state.

## 4. Probability (estimate)
- Offline model (`tol/evald.cpp`): real picture, every list end, 22 captured sound states. Against 190 real triggers it agrees on 151.
- Density in bank 0x20: 1680 writes in 1,429,428 evaluations, 1.4e-7 per 8-byte start. Four key starts: 2^-20.7 per derail (`tol_density.py`).
- Farm pictures: 4,059,770 evaluations (about 2.7 million without repeated pictures), 1 key-start hit, 2^-21 to 2^-22. One event, so good to about a factor of ten at best.
- Times 0.75 (key bit) and 0.09 (17 of 195 triggers survive, earlier data): **about 2^-25 per derail**, about 2^-21 per surviving trigger.
- Rate: 3103 derails in 40 minutes on 3 processes, about 4650 per hour. Blind search: roughly 500 to 1500 hours for one hit, about ten times that
  for a surviving one.
- Guided search needs far fewer tries **if** the sound state can be steered onto a picture's list end. That is not shown.

## 5. Search log
| Run | Size | Result |
|---|---|---|
| `farm.101/102/103` | 40 min, 1825 plans, 1186 base derails, 1917 variant derails | 0 pool hits; picture check ok 46 times |
| `focus.11/12/13` | 10 min, 3317 tries, 1113 derails | 0 at list end 0x1D2220 |

- The farm ran with the first pool, which also held two addresses that later proved deadly and the stars-only starts. All 4 offline hits are save-block starts:
  0x207700 once (picture 5942301d, end 0x1D2220, state 20), stars only 0x207720 once and 0x207728 twice (same picture in two seeds).
- Focus run: C buttons (sometimes A, B, Z) over the last 6 to 60 polls. **The picture row stayed identical in all 1113 derails while the list end took dozens of
  values**, so with R held sound and picture can be changed separately. Ends stayed at 0x1D1F50 to 0x1D2170 or 0x1D5020 and up, never 0x1D2220.
  That end does occur with other movement plans.
- At end 0x1D2220 the other 21 sound states write elsewhere, so reaching the end alone is not enough.

## Payoff (estimate)
Key 2 straight after VCUtM would skip the basement, BitFS, Bowser 2 and DDD. Movie: leaves VCUtM at VI 5051, back in the lobby at VI 10902 (`timeline.txt`).
N-03 puts the saving at about 97.8 s before the cost of the write. Bowser in the Sky and Bowser 3 remain. Nobody has played it to the end, even forced.

## Limits and deviations
- Everything above except the derails themselves is forced or modelled. Farm and focus tries start from save states of an input-only run.
- The focus run came on top of the 40-minute search budget. A fifth process ran for a few minutes at times (short tests beside farm and sweep).
- Survival was not measured for the new pictures.

## Next
1. Capture sound states at many list ends with R held, and re-evaluate the 565 distinct pictures with those states. Offline, cheap.
2. Vary the sounds from before poll 2250 (jump voices, camera clicks) to reach list ends 0x1D2180 to 0x1D2300 on a fixed picture.
3. Only then a guided search. A hit must be replayed from power-on at least twice with a control.
