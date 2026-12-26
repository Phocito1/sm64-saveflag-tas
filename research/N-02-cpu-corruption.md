---
id: N-02
title: CPU-side memory corruption, apart from the audio RSP
level: no useful primitive found. Audit L1, detector controls L2, input fuzzing from movie states (not replayed from power-on)
version: us
status: dead for the 1 Key route within the budget spent; other levels not tested
---
## Claim
Some controller input makes the CPU store (or call) outside the object it means to, early in a run, in a way that reaches a useful target
(`gDebugLevelSelect` 0x8032D58C, save flags, or the credits payload at 0x8033B250).

## Disproved if
The audit finds a guard or fixed data for every candidate, and the store watch shows no new out-of-place store in fuzzing from movie states,
with a control that proves the watch can see one.

## Budget
Planned 4 hours x 4 processes. **Spent: about 3 process hours** (three 45 minute runs, one stopped after about 15, one of 35). The disproof condition is met
for what was sampled, not for the planned hours.

## Tool
- `scripts/cor/` builds a separate emulator (own copy of the ares source) in `external/n64headless_cor`. `build2` is the current one. Observation only.
- `scripts/cor_syms.py`: symbols including file-local statics, read from the IDO `.mdebug` tables.
- Learned set: every (store pc, caller, region) of the stereo US 1 Key movie from power-on, 261,145 keys (`runs/cor/keys_movie.npy`, `learn.txt`).
- Events: store outside RAM, store into code, store or load in a deactivated object slot, `jalr` to a non-function, CPU exception,
  known store in a new region, and (`build2`) load of an **object pointer whose slot was unloaded after the pointer was stored** (generation tag per word).
- Stereo is used, so the known audio RSP overrun does not disturb the result. The CPU runs in the interpreter.

## Controls (`scripts/cor_control.py`, `runs/cor/control.txt`)
| Control | Result |
|---|---|
| Negative: movie input, 8 states, 100 polls each | 0 memory events. 61 "new code" entries from interrupt timing in one window |
| Positive, L2: `gNumStaticSurfaces` = 2298 | caught, 40 events. Overflow lands in free heap |
| Positive, L2: `gNumStaticSurfaceNodes` = 6998 | caught, 8 events |
| Positive, L2: `gMarioPlatform` = a free slot | caught, 5 loads |

The negative control reuses the training movie, so it tests repeatability, not the false alarm rate on unseen play.
The pointer tag has **no positive control**; its evidence is that it fires on list links and on the Bowser key camera pointer.

## Fuzzing (`cor_fuzz.py`, `cor_rates.py`, `cor_report.py`; seeds 1 to 4)
Trials are 120 to 160 polls from save states of the input-only movie. An event is counted the first time a process sees it.

| | Input only | Speed or position forced (L2) |
|---|---|---|
| Trials / polls | 694 / 93,050 | 465 / 33,582 |
| Reached a parallel universe distance | **5** | 241 |
| Store outside RAM, store into code, odd call | 0, 0, 0 | 0, 0, 0 |
| Trials with a new exception | 2 | 3 |
| Trials with a new store in a deactivated slot | 11 | 9 |
| Timer stopped 60 VIs or more | 9 | 207 |

- Input-only stops: 4 are a slow area change in the castle (71 VIs in the one replayed), not a hang. The other 5 are at very high speed; both logged exceptions are
  the known matrix conversion crash in `mtxf_to_mtx`.
- Judging by the function names, the stores into deactivated slots are objects finishing their own update after deleting themselves. The slot is not reused until
  later, so nothing else is hit.
- Forced only: a NULL floor read crashes `geo_painting_update` and `cutscene_enter_painting` in the castle. A crash, not a write.
- **Weak spot:** input-only fuzzing hardly ever reached extreme positions, so for that the evidence is the forced column, which is L2.

Stale object pointers: 66 movie windows and 252 fuzz windows (seed 11). Same list in both. Apart from list links and the stack there are two:
`gSecondCameraFocus` in `update_boss_fight_camera` (read only) and `gMarioStates[0].marioObj` in the mirror room on an area change (read only).

## How close the unchecked pools get
| Pool | Limit | Highest seen | Note |
|---|---|---|---|
| Surfaces | 2300 | 2160, castle area 1 | every live object's collision at once gives 2220 (`cor_pools.py`) |
| Surface nodes | 7000 | 4640 | cell indexes are clamped |
| Matrix stack | 32 | 18 | |
| Text labels | 52 | 9 | |
| Object slots | 240 | 179 (`gObjectCounter`) | |
| Graphics pool | 51,200 bytes | about 36,200 (tail 28,304 + head 7,944, separate maxima) | when full, `alloc_display_list` returns NULL and the caller crashes |
| Sample DMA requests per audio frame | 64 | 10 | see below |

## Candidates, ranked
1. **Sample DMA request array** (L1, not reached). `load.c:306` has no bounds check. In US memory the array ends at 0x80226300. Request 65 would overwrite
   `gAudioDmaMesgQueue`, 67 the destination pointer of `sSampleDmas[0]`, 68 a DMA length. That would be a ROM to RAM copy to a wrong address: the best shape of
   primitive found here. Peak is 10 of 64 in 252 random trials. A rough estimate (16 notes, pitch clamped below 4x, 2304 samples per buffer) stays under 64.
2. **Stale parent pointers** (L1). About 60 behaviour writes go through `parentObj` or `prevObj`. Written values are small integers, flags or positive floats,
   none of which is a valid RAM address if it lands on a pointer field. A crash is likely, control is not. Not on the route.
3. **Self-eviction when slots run out** (L1). `allocate_object` can unload the object that is running. The spawners I read check for a free slot first
   (`try_to_spawn_object`, `water_objs.inc.c`). Not every unimportant object was checked.
4. **File select with file index -1** (known, see prior-art.md). "Yes" clears a fixed buffer, then stores through the word before `sMainMenuButtons`.
   That word reads 0 while the menu is live (`runs/cor/menu.txt`), so by the source it stores to address 0x14 and crashes. Not performed by input.
5. **Surface pool overflow** (L2 forced). Harmless in the forced test, and out of reach on the route.
6. **Model table entries pointing to freed memory** (`cor_models.py`). On the route only VCUtM has them in play (11 ids). That is H-0004, already closed.

## Dead by reading
Goddard display lists (checked, `renderer.c:787-837`), profiler arrays, Mario animation id (compared unsigned, `memory.c` `load_patchable_table`), painting warp
index (range checked), Bowser camera writes (intro cutscene only), held object recursion (`GEO_HELD_OBJECT` is only in Mario's model).
A clang scan for variables read before being set (`scripts/cor/uninit.sh`, `runs/cor/uninit.txt`, 99 warnings) was triaged by name and by reading selected cases;
no store index or pointer that input can steer was seen. The scan does not cover assembly, and goddard had parse errors, so its flow warnings are incomplete.

## Failures of method
- The first forced controls did nothing because the counters are reset each frame; the static counts had to be forced.
- "Timer stopped for 60 VIs" is too short: a normal castle area change takes longer.
- Five processes ran for a few minutes (limit is four); one of my own was stopped to correct it.

## Not covered
Levels off the 1 Key route, wiggler and chain chomp levels, act select, dialog state, heap exhaustion, input-only parallel universe play in quantity.

## Next
Use the same watch on input that really reaches parallel universes: take the movie's own stretch around polls 2190 to 2450, vary only the stick and the frame of
each jump, and require distance over 32767 in every trial. Stop after 1000 such trials without a store outside its learned region.
