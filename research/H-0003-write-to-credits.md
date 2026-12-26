---
id: H-0003
title: Reach the credits from a derailed RSP
level: L0
version: us
status: open
time_saved_estimate: unknown
---
## Claim
The derailed RSP can be led, by input only, to write RDRAM values that make the game's own code start the ending, either
directly (warp or play-mode variables) or by running a small payload.

The full claim is still L0. Its second half is L2: **8 bytes `xxxx 0017 0001 xxxx` at 0x8033B250 start the ending, also when the
real RSP microcode writes them.** Details, all targets and limits: `payload-analysis.md`.

## Prior art
StevenNL2000's write-up proposes a bootstrap that takes over the CPU. Writing game variables directly from the RSP, with
no CPU code, was not found in the sources read so far. See also `prior-art.md`.

## Code path
- `src/game/level_update.c:823` `initiate_delayed_warp` reads `sDelayedWarpOp` and counts `sDelayedWarpTimer` down, called every
  unpaused frame (`:989`). Op 0x17 runs the credits warp (`:851-855`), op 0x15 goes to The End (`:841`).
- Ending cutscene: `src/game/interaction.c:828` (`ACT_JUMBO_STAR_CUTSCENE`). Forcing that action from the castle fails (L2).
- RSP side: `rsp/audio.s:361` SAVEBUFF and `:873-1106` RESAMPLE both DMA to the 24-bit address in the command's second word.

## Disproved if
Every useful target needs data that no input can place in the RDRAM the RSP reads, or cached copies always hide the write.
**Neither holds (L2):** matching data is already in RDRAM and DMEM, and the target's cache line is clean and absent while audio tasks run.
New condition: no input-reachable derailment gives an RSP write to 0x33B250 (or another target in the table) with usable data.

## Search budget
Payload pass: about 1 of 4 hours used. Next step budget: 4 hours for the address search below.

## Experiments
| Date | Engine | Command | Seed | Result |
|---|---|---|---|---|
| 2026-12-25 | headless ares v148, RDRAM forced | `pay_targets.py`, `pay_more.py end/inside` | none | 0x17 plays the whole ending with no input: Peach +23 VIs, The End +16870. 0x15: The End +370. Works in Castle Grounds and Castle Inside |
| 2026-12-25 | same, audio command list forced | `pay_rsp.py`, `pay_vec.py` | none | RSP itself writes the block, 4 payload forms, 24 of 24 start frames each |
| 2026-12-25 | same | `pay_moving.py 11..14 12` | 11 to 14 | 32 of 32 unpaused, 0 of 16 paused |
| 2026-12-25 | same | `pay_state8.py` | none | 108 derailed runs: the usual write to address 0 never carried payload-like bytes |
| 2026-12-25 | same, input only | `pay_static.py`, `pay_dyn.py`, `pay_pad.py` | 1 to 4 | matching data is common. One controller frame puts the word 0x0033B250 at 0x80367054 |

## Conclusion
Open. The payload problem is small: no player data is needed, only the address. The missing step is a derailed command whose second word is
0x0033B250 (or an RSP jump into SAVEBUFF or RESAMPLE with that value in register $25) at a moment when the bytes being saved match.
