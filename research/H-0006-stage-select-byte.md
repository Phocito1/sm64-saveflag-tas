---
id: H-0006
title: One non-zero byte opens the hidden stage select, and the ending is a stage
level: L2 for the effect (byte forced), L0 for making the write by input
version: us
status: dead for the audio route; the target stays valid for a short CPU-side write, none known
time_saved_estimate: unknown until a write by input exists
---
## Claim
If any RSP or CPU write leaves a non-zero byte at `gDebugLevelSelect` (0x8032D58C), the next fall out of a level, death or Exit Course opens
the hidden stage select. From there the player picks stage 34 (Bowser 3) or stage 25 (The End) with the controller.

## Prior art
The stage select itself is well known as a cheat-code/debug feature. Whether anyone has proposed it as the target of an input-only
memory write has NOT been checked yet.

## Code path (L1)
- `main.c:55`: `gDebugLevelSelect` is one byte, any non-zero value counts.
- `level_update.c:826`: with it set, every delayed warp op with bit 0x10 (death 0x12, falling out 0x13, star exit 0x11, game over 0x14) calls `warp_special(-9)`.
- `level_update.c:1019`: the same for Exit Course in the pause menu.
- `levels/scripts.c:126`, `:145`: -9 runs `level_intro_entry_4`, the stage select (`title_screen.c:86`). It sets file 4, act 6.
- `level_update.c:1183`: with it set, the intro cutscene is skipped as well.

## Experiments (byte forced in RDRAM, everything else controller input; ares with real pictures)
`scripts/debug_select.py`, logs and pictures in `runs/dbg/`. Base: US 1 Key movie with the headset menu in front.
| Case | Byte | Written at poll | Result |
|---|---|---|---|
| ctl | none | - | falls out of VCUtM to Castle Grounds as usual, no stage select |
| a | 01 | 2200 | falls out, stage select at video frame 5101, stage 25: "The End" picture (`a_end.png`) |
| b | 5A | 2230 | same |
| c | C3 | 2200 | stage 34: Bowser 3 arena loads, Mario standing |
| d | 01 | 2215 | stage 21: Bowser in the Sky loads |

## Neighbours (from the US map)
| Address | Variable | If overwritten with junk |
|---|---|---|
| 0x8032D580 | `gNumVblanks` | counter, incremented every video frame, **same 16-byte cache line** as the target |
| 0x8032D584 | `gResetTimer` | non-zero starts the reset sequence (`game_init.c:674`): bad |
| 0x8032D588 | `gNmiResetBarsTimer` | used only in a reset: harmless (L1) |
| 0x8032D58C | **`gDebugLevelSelect`** | target |
| 0x8032D590 | `D_8032C650`, then `gShowProfiler`, `gShowDebugText` (0x8032D598) | 0x32D590 +8 bytes: harmless. Junk in 0x32D598 kills at the level change (`runs/tol/bisect.txt`, L2) |
| 0x8032D5D4 on | `gGlobalTimer`, framebuffer indexes, controller pointers | pointers: bad |

So 8 aligned bytes at 0x8032D588 need only one non-zero byte (255 of 256 random values), against 15 to 16 fixed data bits for the
credits payload at 0x8033B250.

## Open problems
1. No input makes this write yet.
2. **Cache, a serious problem.** The CPU writes this line every video frame. In the critic's read-only check on the survivor (`verify/crit_cache_line.py`) the
   line was dirty at the start of 150 of 150 audio tasks and still dirty at the end of 115 of 150, so most RSP writes there would be lost when
   the line is written back (about 2 extra bits). The forced writes in the table were made between video frames and are not a rate.
3. For the picture-driven RESAMPLE write the high address half comes from a pixel, whose lowest bit is 1 in 99.6 % of pixels. 0x32 is even, so this bank
   is hard to reach that way. Banks 0x33, 0x31, 0x25 and so on are not. Other write paths and sound-driven tasks do not have this limit.
4. Odds: a slot-averaged count in the offline sound model gives about 26.7 bits per derailed note for one target of this kind, against more than 33
   for the credits block (critic, 680,000 random runs, L1). One such target alone is still out of reach; a pool of a few hundred would not be.
5. Whether showing "The End" without beating Bowser counts as finishing is a rules question. Stage 34 plus a normal Bowser 3 win avoids it.

## Disproved if
No natural or searchable write covers the byte without killing the game, after the targets with the same effect are pooled (see the workflow of 2026-12-25).
## Search budget
Four hours of background search.
## Conclusion
**Dead for the audio glitch** (2026-12-25). The effect stands (L2), but the glitch cannot deliver it at a reachable price:
- 84 % of its scattered writes in the offline model are 0x20 bytes long. Forced 0x20-byte writes at all four slots that cover the byte (0x8032D570 to
  0x8032D588) killed the game in 34 of 34 trials, because they also hit `gResetTimer` or `gShowDebugText`. Rerun of the log check: `verify/pool_slots.py`.
- 8 bytes at 0x8032D588 work (8 of 8), so one slot and the rarer write length are left: about 29.7 bits per later derailed task, 32.7 with cache loss
  (estimate, [N-05](N-05-sound-pool.md) review; 5 of 40 forced writes survived the cache, `runs/tol/cache.txt`).

The byte is still a good target for a different kind of write: short, and made by the CPU, which has no cache problem. None is known
([N-02](N-02-cpu-corruption.md)).
