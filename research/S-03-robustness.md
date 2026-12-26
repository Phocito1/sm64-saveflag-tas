---
id: S-03
title: Does the save-flag method work outside our one emulator build?
level: see each claim
version: us
status: open, negative so far. Reviewed by a skeptic - the BizHawk flag change is a wipe of RAM, not a usable hit
time_saved_estimate: none (this is a check, not a faster run)
---
## Answer
- **The run itself works only in our recompiler build.** The 19 known hits I tested (all with the same picture and the same list end) all lose their write in the interpreter build, in the mixed build and in BizHawk.
  In our own build one extra clock per DMA row loses all of them too, and a 2 % shorter step between CPU and RSP (j=4000) loses 9 of 19. The derail itself always happens (interpreter, knobs) or mostly happens (BizHawk).
- **The glitch does change the save flags in a second setup:** one input changes them in BizHawk's Ares64 from power-on, input only, 2 of 2 runs, to 06a406a6 (Key 2 and upstairs door bits set). L3 in BizHawk.
  But it is a **wide overwrite of memory, not the aimed 0x20-byte write**, the bits are luck, and **the game never comes back** (still stopped 5508 video frames later). It does not help the run.
- **No hit at all in our interpreter build** (5442 derails, search from states).
- The cause is timing of a few clocks that changes audio buffer sizes. No setup here can tell which sizes a console would give.

## Words
- rr = our build (ares v148), CPU and RSP recompiler. This is the setting of the run. ii = same build, both interpreters. ri = CPU recompiler, RSP interpreter.
- BizHawk = BizHawk 2.11.1, core Ares64, which is ares v138. It is a second build, but **the same emulator family**, so it is a weak second core.
- Knobs (my test build `external/n64headless_rob`, not used for any run): `j` = clocks between CPU and RSP/AI steps (ares: 4096), `s` = extra clocks per SP DMA row,
  `p` = extra clocks per cartridge DMA, `a=1` = exact audio length reads.
- Time unit: video frames (VI) from power-on. 1 clock = 1/187.5 MHz.
- "From a state" = the setup's own save state at poll 2248, made by input only. Research, L2. "Power-on" = fresh process, input only, no state, no RAM write.

## Step 1: where do the setups split?
Recordings of hit 2 from power-on, 5100 VI (`runs/rob/rec_*.pkl`, compared in `runs/rob/cmp.txt`, scripts `rob_rec.py`, `rob_cmp.py`). Input only, no state.

| ii against rr | Where |
|---|---|
| First cartridge DMA starts 20 clocks apart | VI 14 |
| First audio task starts 0.92 ms apart | VI 57 |
| First different audio length read (208 against 212 bytes, one sample) | VI 60 |
| First different audio buffer **size** (2176 against 2112 bytes) | VI 83, still in the boot, before any input |
| First different cartridge DMA order | #560, about VI 530, menus |

- ri against rr: the boot is the same up to the first RSP task. Audio tasks start 24 clocks apart from VI 63, the length read differs at VI 151, the buffer size at VI 555.
- Audio tasks take almost the same time in all setups (first 400 tasks: mean difference about 1 microsecond, never above 10).
- At the same game timer Mario is identical in all 2314 frames. The audio frame count is the same at every timer I looked at, the audio random number at nearly all.
  So it is **not** the random numbers, and not other samples.
- About half of the 5013 audio buffers have another size.

**Cause (L1 + recordings):** the game sizes each audio buffer from the audio length register and rounds down to 16 samples (`external/sm64/src/audio/external.c:726, 757-765`).
A few clocks in RSP, DMA or CPU/AI step order move that read by one sample. Now and then this crosses a rounding edge, and from there on the command lists have other lengths.
The derail needs one exact list end (0x1d1f40) and one of a few RSP register states, so it is lost.
It is a timing difference (RSP task length, step order, AI read), not a cartridge DMA difference.

BizHawk has one more difference (L2, `runs/rob/trace_bhr.log`, `trace2_bhr.log`): **there the derail comes one audio frame later**. The list ends are then mostly
0x1d2000 to 0x1d24a0, and in the plans of our run the next picture (de066b40) is already in the frame buffer. So the list end of our run cannot be reached with that picture.
My first 8,500 tries in BizHawk aimed at the wrong place for this reason.
From power-on BizHawk starts the game 28 VI earlier (timer 1 at VI 160 against 188). Its audio buffer sizes differ from audio frame 6 on, in the boot, before any input (`runs/rob/bhrows.txt`).
Audio frame count and most random numbers (2243 of 2314) are the same at equal game timer.

## Step 2: which one is closest to a console?
From the ares source only (L1, `external/ares-src/ares/n64`):
- The authors' own "all accuracy flags" switch selects both interpreters (`accuracy.hpp:2-7, 17`).
- With the CPU recompiler the RSP and the audio chip may lag up to 4096 clocks (`accuracy.hpp:9-10`, `cpu/cpu.cpp:124-172`). An audio **status** read forces a sync, an audio **length** read does not
  (`ai/io.cpp:5-8` against `:18`). So rr can read an old length. This is a property of the emulator, not of the console.
- So **ii is the most faithful of the three by design**, BizHawk is an older version of the same code, and rr (our run) is the least faithful in exactly the value that matters.
- **None of them predicts a console.** The RDP takes no emulated time (`rdp/rdp.cpp:29-35`, `vulkan/vulkan.cpp:128-130`), SP DMA has a fixed cost without bus contention (`rsp/dma.cpp:24`),
  cache misses cost a flat 40 clocks (`cpu/dcache.cpp:7,16`).
- Unknown: real RDP time, bus contention, and how much the audio and video clocks drift between two power-ons. If they drift by one sample, even one console would not repeat itself. Nobody has measured it here.

## Step 3: is the result stable?
60 inputs: 3 published hits, 13 `chk_*`, 4 `new_*`, 40 random derails (seed 503). Each from the setup's own state (L2). `rob_batch.py`, `rob_keep.py`.
In rr 41 of the 60 have a first write and 19 of the 20 known hits change the save flags. `pair_hit_1` is the exception: it hits from power-on (`runs/rob/ens2.jsonl`) but not from the state.
So states are a good but not a perfect guide, and the table is L2.

| Setup | Derails | Same picture | Same list end | Same first write (of 41) | Known hits that keep their write (of 19) |
|---|---|---|---|---|---|
| rr, j=4000 | 60 | 60 | 51 | 31 | 10 |
| rr, j=512 | 60 | 60 | 8 | 5 | **0** |
| rr, a=1 | 60 | 60 | 18 | 11 | **0** (3 change by a wide spray) |
| rr, s=1 (one clock more per DMA row) | 60 | 60 | 7 | 4 | **0** |
| rr, p=1000 | 60 | 60 | 0 | 4 | **0** |
| ri | 60 | 60 | 16 | 11 | **0** |
| ii | 60 | 60 | 18 | 11 | **0** |
| BizHawk (recompiler) | 52 stopped | not compared | not read | not read | **0** (`runs/rob/batch_bhr.log`) |

- One random derail (`rand_A003`) sprays over the save block with the same bytes in rr, in rr with a=1 and in ii (flags 62d96319, no Key 2 or upstairs bit). From a state, L2. Not useful.
- Power-on check of the knobs (`runs/rob/ens1.jsonl`, 15 of 48 jobs done, then stopped): hit 2 keeps the write at j=4095, 4090 and 4000, loses it at 3500, 3000, 2048 and 1500.
  Hit 3 keeps it at 4095 and 4090, loses it at 4000 and below.
- **The derail and the picture are robust. The aim is not.** One extra clock per DMA row is enough to lose every known hit.

## Step 4: a hit in a second setup
**Our interpreter build (ii), picture 3e0aa760:** 48 tails with moved speed decays, up to 144 late C-down patterns each, 5442 derails (`rob_steer.py`, `runs/rob/steer_ii.*`). From states, L2.
- 26 reached the right list end 0x1d1f40 (0.5 %, in rr it was 77 of 10,512, 0.7 %). None wrote to the save flags. They wrote to 0xf0d888 or 0xac73e8, so the RSP state was wrong each time.
- 56 changed the save block by a wide spray. None had an aimed write. In rr the same kind of search gave 17 aimed writes in 10,512 (`runs/pair/steersum.txt`), so about 9 were to be expected here.
  I do not know why the good RSP states did not come up.

**BizHawk Ares64, recompiler setting:** about 18,000 tries from states, L2 (`rob_bizhawk.cs`, `runs/rob/steer_bhr.51` to `.55.log`).
- About 8,500 with picture 3e0aa760 (wrong target, see step 1) and about 9,500 with picture 7cbc8688, which has a place at list end 0x1d21c0. That end was reached at least 22 times, never with an aimed write.
- 205 tries changed the save block: 204 with two repeating patterns (8037e20c, 10451085) without use, and **one with flags 06a406a6**.
- That one from power-on: `runs/rob/bhhit53_0.json`, controller input only, no state, no RAM write. Save flags change at VI 5000, poll 2313. The game timer stops at 2313 and was still
  stopped 5508 VI later (VI 10500, `runs/rob/play_bhhit53_0b.log`; first fresh run `play_bhhit53_0.log`). **L3 in BizHawk** for "input changes the save flags to a value with key bits".
- All 48 bytes I watch are overwritten with a counting pattern, so it is a wide write and other game memory is most likely lost too. I did not measure how wide, and I did not make a stereo control run.
- The same input in BizHawk's **interpreter** setting: the game stops, flags stay 0 (`play_bhhit53_0_int.log`). In rr: derail, no write. So this hit is just as fragile.

## Step 5: console behaviour the run relies on
| Behaviour | What the project knows | State |
|---|---|---|
| Audio buffer timing to one sample | steps 1 to 3 | not predicted by any setup |
| Reads beyond 4 MB of RDRAM give 0 | `rdram/rdram.hpp:13` (reads 0), `:81` (writes dropped). Test notes for the console: "usually 0 but sometimes differs" (`rsp-derail-analysis.md:141`) | **the way back depends on it.** The stand-still of hit 2 is 130,551 long reads from 0xdfffc0 to 0xefff68 (`N-06-pairing.md:126`). A non-zero word can end it another way |
| Long read with a skip (count 255) | ares does what the documentation says (`rsp/dma.cpp:68-75`), but the console test has no case with a skip (`rsp-derail-analysis.md:140`) | documented, not tested. **The write itself depends on it** |
| Time of the stand-still | fixed 3 clocks per 8 bytes (`rsp/dma.cpp:24`) | the length on a console will differ |
| Jumps to addresses that are not a multiple of 4 | hit 2 runs 101 instructions at such addresses (PC 0x947 ..) in the task that makes the write (`runs/rob/ops_hit2.txt`). ares drops the low two bits when it fetches (`memory/lsb/readable.hpp`, word mask) | not documented in our sources (`rsp-derail-analysis.md:143`). **The write depends on it** |
| Reserved RSP opcodes | none were run in the two derailed tasks of hit 2, in the parts I recorded (write task complete, start and end of the long one) | hit 2 does not need them. Other hits not checked |
| Picture in the frame buffer when the audio task starts | RDP time is not emulated | open. A console could show the picture before or a half-drawn one (`rsp-derail-analysis.md:146-147`). BizHawk already shows the next one |
| CPU cache hiding the write | "cache does not lose the write" (INDEX, N-01), ares model only | open on a console |
| 8 MB instead of 4 MB | same result in ares (`fz_expansion.txt`) | with 8 MB the reads above 4 MB hit real memory on a console |

The opcode trace is power-on and input only, with the RSP interpreter switched on 2300 polls in. List end, write and flags (80deb6b2) stayed the same as in the plain run.

## Failures and warnings
- **Bug that spoils searches from states (others should know):** a derailed RSP can send the RDP a command that makes ares stop the RDP ("4-bit VRAM pointer crashes the RDP").
  That stop is not part of a save state (`vulkan/vulkan.cpp:23, 35-37, 218-221`), so all later tries in the same process run without pictures. The message is in the logs of
  farm.101, 402, 403, 501, 503, 505 and 506. Their later tries are probably spoiled. Power-on results are not touched. My test build resets it after every state load.
- My first two interpreter searches (seeds 41 to 44) hung on this or on a stopped game. No results from them. Seed 45 is the one that counts.
- `rob_bizhawk.exe play` first had no end when the game stops before the input ends. I stopped it by hand and ran it again with a progress line.
- A search over 220 other pictures for BizHawk's list ends (`rob_bwin.py`) and 118 recorded ones found no new place.

## Not done
- No finished run in a second setup, so nothing to join to the route. No skeptic check of this page. No console test. No emulator of another family with a correct RSP is here.
- BizHawk's interpreter setting: one input only. No search there.
- The bank of random derails was not traced DMA by DMA in BizHawk (no DMA log there).

## Files
`scripts/rob_*` (tools), `scripts/rob_ares/` (patch and build of the test core), `runs/rob/` (logs).

## Review (skeptic, 2026-12-25, night)
Own player `verify/sp_review_play.py` (jobs in `sp_review_jobs.py`), logs `runs/sp_review/`. Every run below is a fresh process from power-on. The emulator library is behind a whitelist: only start, frame,
input list and read calls can be made, so no RAM write, hook or state is possible. ROM SHA-1 checked, blank EEPROM, 4 MB, vk build unless said. VI = video frame. At most 8 emulators.

BizHawk was played with my own small program (`verify/sp_review_mkbh.py` writes it), from power-on, no state, memory only read.

**Verdict: the negative part stands, the positive part (a save-flag change in a second setup) is worth nothing.**

| Claim | Verdict | Evidence |
|---|---|---|
| The run does not carry over | **holds, and also for the new hits** | fast_3, fast_4 and v3 in our interpreters and both mixed settings: 0 of 9 write. In BizHawk's recompiler setting: 0 of 3 |
| One extra clock per DMA row loses the write | **holds** | s=1 loses it for v2, v3, fast_3 and fast_4, from power-on. p=1 (one clock per cartridge DMA) and a=1 lose it too |
| j=4000 keeps some | **holds** | from power-on kept by v2, v3 and fast_4, lost by fast_3 |
| BizHawk input sets the flags to 06a406a6 | **reproduced, but see below** | VI 5000, poll 2313, still stopped 5,201 VI later. The stereo control that was missing is clean: flags 0, game runs |
| "L3 for: input changes the flags to a value with key bits" | **true to the letter, misleading** | see below |

**The BizHawk "hit" is a wipe of the memory.** I dumped all RAM frame by frame (`verify/sp_review_width.py`). From VI 4991 on, a counting pattern moves up through RAM from about 0x4000 to 0x247100, in bands,
about 0x2E000 bytes per frame. It passes the save block at VI 5000 and stops at VI 5002, when it has reached the game's own code (starts at 0x246000). The flags get a value because everything does.
This cannot be used, and it cannot be made survivable by later input, because the code is gone. The key bits are not a sign of a second setup working.
v3 with knob a=1 ends in the same kind of wipe, with the flags 8037e20c, which is one of the two repeating patterns this track saw 204 times.

So the track's result is: **no save-flag write that leaves the game alive in any second setup.** The right status is "open, negative so far", not "progress" as in its report.

**What the track missed**
- Its 60 inputs were all from old plans. **Newer plans do survive in other setups.** S-01's picture b8ef2c8e derails and goes on in our interpreter build and both mixed settings (3 inputs, 9 of 9, 5,000 VI),
  and in BizHawk with both CPU settings (1 input, 2 of 2, to the end of the list, more than 7,000 VI).
  In BizHawk the derail shows as junk written at physical address 0 at VI 4995 and 4997 (recompiler), 5001 (interpreter); the stereo control has no such write.
- In the interpreter build input B of that picture has the right picture and the right list end (0x1D1F20). Only the RSP state is wrong.

**Not rerun:** the 60-input table, the 5442 interpreter derails, the 18,000 BizHawk tries, and the clock recordings. Read only.
