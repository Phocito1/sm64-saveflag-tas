# What the RSP does after the headset pan overrun

Version: US (SHA-1 9bef1128717f958171a4afac3ed78ee2bb4e86ce). Date: 2026-12-25. Belongs to H-0001 and H-0003.
Highest level reached: **L2**. Every dynamic result below used save states and a forced value (the sound position given to
`get_sound_pan` and `get_sound_volume`, or the pan itself, or poked pixels). No natural trigger was found or searched for.
The `skeptic` agent was not run.

Engine: ares v148 headless, two builds. "Plain" draws nothing (RDP commands are only counted). "vk" is the same host with
paraLLEl-RDP, so pictures are real (`scripts/rsp_vulkan`, `scripts/rsp_vk.py`). Times are game frames (`gGlobalTimer`, 30 per
second) or VIs (about 60 per second). No run timing is claimed.

**Later correction:** natural triggers exist ([natural-trigger.md](natural-trigger.md)). In the ones traced, the first derailed task takes the
A_INIT branch (CLEARBUFF, `synthesis.c:1393-1397`), not the aResample overrun of section 1, and makes no stray write to address 0.
Results with their real pictures: [rsp-natural-pictures.md](rsp-natural-pictures.md).

## Short answer
- Yes, the RSP can be led to take a command from RDRAM that input controls: **framebuffer 1**. In the most common class, one
  command, its handler address, its segment table and its buffer settings are all pixels of the picture. (L2)
- With only the controller input of the last 4 game frames changed, and the same command list end, the RSP wrote to different
  addresses. (L2)
- No useful write (warp, play mode, credits) was produced by a natural picture. Poked pixels did give an exact write. (L2)
- The game rarely survives: 21 of 600 forced runs with real pictures. This is the main obstacle. (L2)

## 1. Step by step
Lines are `external/sm64/rsp/audio.s` unless noted. Traces: `scripts/rsp_trace.py`, wait 30 (recovers) and wait 31 (hangs).

1. **Overrun.** `src/audio/synthesis.c:1369-1370`: `aSetBuffer(0, NOTE_PAN_TEMP+8, TEMP, panShift+bufLen)`, then `aResample`.
   Seen: `08000208 00004090`, `0500021a 001d7590`. 0x4090 = 0x3f80 (table value) + 0x110 (bufLen). (L2)
2. `cmd_RESAMPLE` (873-1106) stores 16 bytes per step from DMEM 0x5c0 (1073) and wraps the 4 KB DMEM about four times. Lost:
   dispatch table 0x10, segment table 0x320, audio struct 0x360, command chunk 0x380, task header 0xfc0. (L2)
3. **First stray write.** The state address was stored at DMEM 0xfd0 (890) and is reloaded after the overrun (1097). By then it
   is two output samples. 0x20 bytes from DMEM 0xf90 go there. Zero samples give RDRAM 0, others give other addresses. (L2)
4. **Dispatch** (227-237) uses the lost table. If it is zero, each command jumps to IMEM 0x000. That is still `rspboot`
   (`rsp/rspboot.s`), because the microcode only fills IMEM 0x080 up. The task flags are zero, so rspboot branches into
   microcode init, which reloads the command chunk from $28 and dispatches to 0 again. $28 += 8 and $27 -= 8 per round, so the rest of
   the real list is skipped one command at a time. (L2)
5. **Long read.** At the list end $27 is 0, and the length sent is 0 - 1. The register holds length 0xff8, count 255, skip 0xff8.
   DMEM 0x380 is the target. 256 rows, stride 0x1ff8. **Only the last row stays: R = E + 0x1fd808** (E = list end). (L2)
6. The row at R refills all of DMEM: `DMEM[a] = RDRAM[R + ((a - 0x380) & 0xfff)]`. The next command runs with it. (L2)
7. **End.** A handler that returns finds $30 <= 0 and $27 = -8, and stops normally at 251-253. So a silent derail runs one
   picture command, unless the target is 0x000 (repeat, row moves back about 0x7f0) or a mid-function address. (L1, seen in L2)

Recovering case (wait 30): 26 long reads, one write to 0x0008d0, BREAK. Hanging case (wait 31): a dispatch value 0x8017 jumps
into `rspboot` at about 0x014, which loads "microcode" from RDRAM 0xff8010 over IMEM 0x080-0xfff, then loops. (L2)

**So IMEM is overwritten in some cases**, not by DMEM wrap but by the `rspboot` loader (lines 13-19) with a wrong source. A
target of 0x?010 to 0x?01c does this. Sources seen after the list-end read: 0x000010-0x000038 (exception vectors, then the
depth buffer from 0x80000400), 0x004000, and out-of-range addresses (`rsp_search_stats.py`). Running a depth buffer as RSP code
is L0 as a plan.

## 2. What lives in the row that decides the command
List ends seen are 0x1d0c28-0x1d47d8 (two alternating audio command buffers), so R is 0x3ce430-0x3d1fe0. All of that is
`gFramebuffer1` (0x3b5000-0x3da7ff): lines 161 to 185. (L2 for the addresses, vk build)

| DMEM use | Row offset from R | Picture |
|---|---|---|
| command word 0, word 1 | 0x000, 0x004 | pixels 0-1, 2-3 at R |
| handler address for opcode op | 0xc90 + 2*op | one pixel, about 5 lines lower |
| in buffer, out buffer, count | 0xfe0, 0xfe2, 0xfe4 | three pixels, about 6 lines lower |
| segment base n (entry 0 is cleared) | 0xfa0 + 4*n | two pixels each |
| data written | depends on out buffer | pixels in the same rows |

- Input reaches this through camera, Mario's position and anything drawn there. Pixels are 16-bit, so 5 bits per colour.
- E also moves with the sounds playing: each extra audio command moves R by 8 bytes, 4 pixels.
- To hit the SAVEBUFF handler (0x254) a pixel needs green 9, blue 10 or 11, red low bit 0: 64 of 65536 values. (L1)
- Picture commands with target 0x080-0x088 reload the list pointer from DMEM, so a picture could name a whole command list. (L1,
  one such case seen in `rsp_snap.py`)
- In the plain build framebuffer 1 holds stale data. Any plain-build result after step 5 is **not** realistic.

## 3. What the outcome depends on
**Pan index** (`scripts/rsp_pan_table.py`, L1; checked with 960 forced runs, `runs/rsp_natural_all.json`, L2). The value is
`gHeadsetPanQuantization[9 - index]`, or `[index]` when that is 0. With bufLen 0x110:

| Class | Indexes -1 to -128 | What happens |
|---|---|---|
| silent (count about 0x1b00-0x7fff) | 90 (-1, -3, -5, -7 to -11, -13, ...) | DMEM mostly zero, steps 3 to 7 |
| copy (count >= 0x8000) | 31 (-2, -4, -6, -14, ...) | the later DMEMMOVE smears DMEM; outcome depends on the sound's samples |
| partial | 2 (-12, -34) | table partly lost |
| no wrap | 5 (-24, -46, -68, -90, -112) | this command does not reach the table |

Index -1 means camera-space x from -79200 to -92400 with |z| >= 22000. In the sweep index -1 was silent in 108 of 120 runs.
Index -5 was less uniform (54 of 120), so the static class is a guide, not a rule: that row holds two x values.

**Volume.** On US a far sound is not silent: `external.c:1228-1260` returns 1 - range, 0.1 or 0.2 (`external.c:274-275`). Only
positional sound effects are affected, not music. (L1) The forced runs had 1 to 5 bad notes per run. (L2)

**Duration** (plain build, waits 100-105; `runs/rsp_natural_dur*.json`, `rsp_natural_other.json`). Survived means `gGlobalTimer` kept
running for 40 VIs. Counts are runs in which the bad pan was reached.

| Far position lasts | Survived |
|---|---|
| 1 VI | 25 of 48 |
| 2 VIs | 63 of 96 |
| 4 VIs | 4 of 96 |
| 4 VIs, sounds near the camera left alone | 3 of 96 |
| until the end (waits 40-99) | 14 of 960 |

With **real pictures** this advantage is gone (`scripts/rsp_survive.py`, seeds 11-15, `runs/rsp_survive.jsonl.*`, controls 100 of 100):

| x | 1 VI | 2 VIs | 3 VIs |
|---|---|---|---|
| -80000 (silent) | 5 of 100 | 5 of 100 | 3 of 100 |
| -100000 (copy) | 3 of 100 | 2 of 100 | 3 of 100 |

**Start frame** changes E and the picture, so it changes the result. **prevPanShift**: after a bad update the next one also runs
LOADBUFF with that count (`synthesis.c:1386-1389`), so a one-update pan still gives a second bad update (L1). Not measured apart:
bufLen other than 0x110, A_INIT notes (1395-1397), one note against several.

## 4. Controlled write
Most promising class: **silent, pan index -1**. It is the nearest position, the most uniform, and its command comes from the picture.

1. **Poked pixels, exact write (L2, plain build).** `rsp_fb_inject.py 61 -80000`. Wanted 0x33b21c, got 0x33b218 (`gMarioStates`
   area), 16 bytes. New address pixels moved it to 0x1c2000. New data pixels changed the bytes to `deadbeef 80246000 00000001
   cafef00d`. The RSP took the next graphics task normally. The game still stopped about 3 game frames later.
2. **Input only changes the picture (L2, vk build).** `rsp_vary_check.py 4 43 -80000 3 ...`. Seed 4, frame 43. Stick held for
   4 game frames. List end 0x1d3bd8 and row 0x3d13e0 in all four:

| Stick | Pixels at R | Handler | Write address |
|---|---|---|---|
| 0, 0 | ff5fff5d ff5ff71d | 0x71d | 0x7dee38 |
| 0, 80 | ff5ff71d ff5ff71d | 0x75d | 0xa1ffe0 |
| 0, 60 | ff9fff5d ff5fff5d | 0x71d | 0xbffeb8 |
| 0, -80 | ffa1ff5f ff61ff5f | 0x71d | 0x03ff00 |

   Each write is 8 bytes and is the next RSP DMA after the long read. The last is in RDRAM, below the main pool. The others
   are above 4 MB, so they do nothing here. `rsp_vary.py` (the original input and 26 others on each of 5 frames) shows the same dependence.
3. **How often** (`rsp_search.py`, seeds 1-4, 101, 102, stopped early by me; 298 branches at x -80000; seeds 101 and 102 leave sounds near the camera alone). Silent 291. A stray write
   after the long read in 115, below 4 MB in 56. Eight branches had one between 0x025c00 and 0x38f800, for example 0x341db0 (`gObjectPool`),
   0x3615f0 and 0x361670 (`sSoundRequests`). IMEM loads after it: 35. None hit a warp or play-mode variable by design or luck.
   Hits depend on exact timing: the 0x341db0 hit (seed 1, frame 29) did **not** repeat in `rsp_vary.py`, which replays without
   the branches in between. Repeats inside `rsp_vary.py` ("original" and "original again") matched in 5 of 5.
4. In the copy class the stray address comes from sound samples. In-range examples: 0x170310, 0x24ff70, 0x2f1cd0 (code
   addresses). Input can only choose which sound and when. Less controllable. (L2 for the addresses)

## 5. SP DMA in ares against documentation
Sources: [n64brew RSP interface](https://n64brew.dev/wiki/Reality_Signal_Processor/Interface),
[RSP core](https://n64brew.dev/wiki/Reality_Signal_Processor/CPU_Core),
[n64-systemtest dma.rs](https://raw.githubusercontent.com/thelemmy/nemu64-test/main/src/tests/sp_memory/dma.rs).
- Length rounding, count, skip on the RDRAM side only, and wrap inside DMEM or IMEM match ares `dma.cpp` and `io.cpp`. (L1)
- The test file has no case with a non-zero skip, and the long read depends on it.
- RDRAM out of range: the test notes "usually 0 but sometimes differs"; ares returns 0 and drops writes. Outcomes that read
  above 4 MB are therefore uncertain on a console. That includes most IMEM loads and many hangs.
- Illegal RSP opcodes and misaligned jump targets are not documented there. Picture dispatch often uses such targets (0x71d).

## 6. What depends on the emulator
- Which picture is in framebuffer 1, and how much of it is drawn, at the moment of the audio task. RDP timing in ares was not
  checked. A console could show the previous or a half-drawn frame.
- All survival counts, and all plain-build results after step 5.
- Steps 1 to 5 use only audio data and documented DMA behaviour, so they are the most likely to carry over.
- An RSP write can be hidden by the CPU data cache. Not tested here.

## 7. What failed
- No natural picture gave a useful write.
- No case combined a chosen in-range write with a surviving game. In-range writes after the long read in surviving runs were in the
  depth buffer, framebuffers 0 and 2, and the vectors.
- Loading a full command list or RSP code from controlled RDRAM was not shown.

## 8. Next experiment
1. Offline picture search. Use `rsp_sim.py` on real frames for pan index -1, over camera angle and Mario position, and score:
   handler in SAVEBUFF or 0x080-0x088, in-range address, then a normal BREAK. A normal BREAK matters most, since it is what
   lets the game live through several bad updates.
2. For the best frames, confirm on the full core with the bad pan held as long as a real trigger holds it (from H-0002).
3. Measure on a console, or a second RDP-accurate core, which framebuffer holds what when the audio task runs.
