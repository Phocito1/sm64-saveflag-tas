---
id: H-0001
title: Headset pan overrun derails the RSP
level: L2
version: us
status: open
time_saved_estimate: unknown
---
## Claim
In headset sound mode, a note whose pan is -0.1 or lower makes the audio microcode overrun DMEM, run garbage commands
and write to RDRAM outside the audio buffers.

## Prior art
Not our discovery. StevenNL2000's write-up ("just a concept"), a PDF from November 2026 that is not included here. A forum post by
gamingto12 (https://forum.tfreedom.org/t/arbitrary-code-execution-in-super-mario-64/1675) reports, secondhand, console
attempts from a hacked save. No clean-save run is confirmed.

## Code path (`external/sm64`, US)
1. `src/audio/external.c:1200` `pan = 0.5 + x / (6 * absZ)`. `absZ` is clamped to 22000, `x` is not. Reached when |x| and
   |z| are both at least 22000. So pan <= -0.1 needs camera-space x <= -79200 (0.6 * 6 * 22000).
2. `src/audio/synthesis.c:1440-1449` `temp = (s8)(pan * 10)` has an upper bound of 9 and no lower bound, then
   `gHeadsetPanQuantization[smallPanIndex]` and `[9 - smallPanIndex]` read out of bounds.
3. `src/audio/synthesis.c:1309-1410` uses those values as DMEM offsets and buffer lengths in audio commands.
4. The audio microcode passes them to RSP DMA, which wraps in the 4 KB DMEM and overwrites its own state.

## Disproved if
No reachable note, frame and pan gives an RSP write that is useful (see H-0003), or no input reaches the pan (H-0002).

## Search budget
Forced-state map: 4 hours of machine time.

## Experiments
| Date | Engine | Command | Seed | Result |
|---|---|---|---|---|
| 2026-12-25 | headless ares v148, RAM register forced (research only) | `pan_sweep.py runs/castle_headset.json runs/pan_sweep.json 30 41` | none, deterministic | 12 start frames x 64 pans from -0.15 to -12.75. All 768 forced runs made at least one RSP write to a page the control never writes. Controls (pan 0.5): 0 of 12. |
| 2026-12-25 | headless ares v148, RSP interpreter, pan forced (research only) | `rsp_trace.py 30 -0.15` and `31 -0.15` | none, deterministic | Instruction trace. Dispatch table, command chunk and task header are lost; after the list end a 256-row read leaves one row of framebuffer 1 in DMEM. Details of all rows here: `rsp-derail-analysis.md`. L2. |
| 2026-12-25 | headless ares v148, sound position forced | `rsp_natural.py runs/rsp_natural_all.json 40 99 all` | none, deterministic | 960 forced runs, 16 positions. 602 went the "silent" way (write to RDRAM 0, then the list-end read). 14 of 960 kept running for 40 VIs. No drawing in this build. L2. |
| 2026-12-25 | same | `rsp_natural.py` with the far position lasting 1, 2, 4 VIs, waits 100-105 | none | Kept running: 25 of 48, 63 of 96, 4 of 96 (runs where the bad pan was reached). No drawing in this build. L2. |
| 2026-12-25 | same, framebuffer 1 pixels poked | `rsp_fb_inject.py 61 -80000` | none | Chosen pixels gave a chosen write: address (0x33b218, then 0x1c2000) and data both followed the pixels. The game stopped about 3 game frames later. L2. |
| 2026-12-25 | headless ares v148 with paraLLEl-RDP, sound position forced | `rsp_search.py runs/rsp_search.jsonl 900 ...` (stopped early) | 1-4, 101, 102 | 596 forced branches with real pictures. At x -80000, 115 of 298 made a stray write after the list-end read, 56 below 4 MB. None useful. L2. |
| 2026-12-25 | same | `rsp_vary_check.py 4 43 -80000 3 ...` | 4 | Same list end, four stick inputs, four different write addresses: 0x7dee38, 0xa1ffe0, 0xbffeb8, 0x03ff00. L2. |
| 2026-12-25 | same | `rsp_survive.py runs/rsp_survive.jsonl 60 11 12 13 14 15` | 11-15 | Far position for 1 to 3 VIs. 21 of 600 forced runs kept running for 30 VIs; controls 100 of 100. L2. |
| 2026-12-25 | headless ares v148 with paraLLEl-RDP, input only from power-on | `rsp_nat_replay.py vk` on `trigger_natural.json`, `mov_trig_idx1.json` | none | Both sync, derail on real pictures, first picture command ends clean, then hang in a later sound task. L3. Details of these rows: `rsp-natural-pictures.md`. |
| 2026-12-25 | same | `rsp_nat_replay.py vk runs/rsp_survivor.json ...`, `rsp_poweron.py` | none | Derails, writes 0x20 bytes to 0x6b18, game keeps running, 5 of 5 replays, longest 900 VIs. L3. |
| 2026-12-25 | same, tries from a state load | `rsp_moat_left.py`, `rsp_moat_buttons.py` | 301-306 | 347 and 463 moat runs, none survived. L2. |
| 2026-12-25 | same, tries from a state load, then all from power-on | `rsp_vc_farm.py runs/rsp_vc_farm.jsonl 1500 ...` (stopped early), `rsp_poweron.py runs/rsp_pictures/all.jsonl 5 runs/rsp_vc_all.jsonl` | 1-4 | 195 different inputs, all derail from power-on, 17 survive, repeated 17 of 17. No useful write. L3. |
| 2026-12-25 | plain build, pixels poked | `rsp_targets.py` | fixed | 1024 handler addresses x 9 fills: about 81% end the task. L2. |
| 2026-12-25 | paraLLEl-RDP build, six pixels poked | `rsp_six.py runs/rsp_survivor.json 2250 400` | none | 12 handler values write the payload to 0x33B250 and start the ending. L2. |
| 2026-12-25 | plain build, flat row poked | `rsp_flat.py runs/rsp_flat.json 2` | none | 32768 flat colours: 26349 end the task, black and white do not. None writes near 0x33B250. L2. |

What the forced runs did, in the title-to-castle state 30 to 41 video frames after first control:
- Always: 0x18+8 bytes from DMEM 0xf90 to RDRAM 0x000000 (the TLB exception vector area).
- Often: the same length to RDRAM 0x0008d0, from DMEM 0x600 to 0x640 depending on pan.
- Often: a chain of reads with length 0xff8, count 255, skip 4088, from about 0x1d0c68. Each covers about 2 MB of RDRAM
  and leaves its last row in DMEM.
- Then either the RSP finishes and the game continues (most even start frames), or the RSP stops and the game hangs (odd ones).

## Conclusion
The derailment is real in this emulator and is common, not rare. It is forced, so L2 only. Not yet shown: a natural
trigger, a write the player controls, or the same result on another emulator or a console.
