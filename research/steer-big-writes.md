# Strategy 2: whole-memory RSP writes and what the CPU does with them

2026-12-25. US ROM (SHA-1 9bef1128717f958171a4afac3ed78ee2bb4e86ce). No skeptic check yet. Scripts `scripts/big_*.py`, logs `runs/big_*`.
Engine: headless ares v148. "vk" = the build with real pictures. "Plain" = no pictures, used only where memory is written by hand.
Continues the work of an earlier agent on the same strategy; its scripts were checked and extended.

## Answer
**Dead as a way to the ending.** The write itself is real and common: 26 of 213 natural triggers make it by input alone (L3). But
1. every natural one leaves the RSP in an endless loop, so no further picture can be drawn, and all 26 runs froze;
2. it always starts at 0x0041C8 (once out of RDRAM), and those rows end at 0x2029CF. They never reach code (0x246000 up) or the warp variables (0x33B250);
3. forced writes at any address, with a picture as data or with hand-made ideal data, gave no ending (table below);
4. the memory The End needs cannot be spared: no address covers the level script command and leaves the main script and the pool state alone.

One useful by-product: a **new 8-byte target**, the current level script command (below).

## 1. Which paths reach a write with count 0 (L1 source, L2 all 1024 targets)
`rsp/audio.s`. SAVEBUFF's front door tests `audio_count` and skips count 0 (`beqz $3, cmd_SPNOOP`), so real list commands cannot do it.
After an A_INIT clear the table is zero and every remaining list command goes to IMEM 0x000, not to a write. Left is the picture command.
Its handler is one pixel. Real microcode, all 1024 targets, 9 fills each (`runs/rsp_targets_idx1.json`, read with `big_targets_stats.py`):

| Handler pixel & 0xffc | RDRAM address | After it | Seen in natural pictures, lines 161-191 |
|---|---|---|---|
| 0x1ac-0x1cc (inside dma_write_start) | the pixel itself: 0x?1a8-0x?1c8 | never ends | 1.4 to 6 % of pixels in VCUtM, mostly 0x41cb |
| 0x1d0 | the list end, about 0x1d1f98 up to the framebuffers | never ends | about 0.5 % in VCUtM (0x41d1) |
| 0x258, 0x25c | command word 1 + segment entry, 24 bits | BREAK, RSP healthy | 0 in 17 VCUtM pictures; 0.5 to 0.7 % at the moat (0x5259) |
| 0x260-0x26c | segment entry (+ pixel) | BREAK | same |
| 0x270-0x278 | the pixel: 0x?270, 0x?278, 0x?330 | BREAK | 0 in VCUtM; 0.3 % in one of two moat pictures (0x1279) |

Each write is 256 rows of 0x1000 bytes, one every 0x1ff8, all with the same DMEM image. The image is the framebuffer row that the list-end read left,
so it is pixels, not zeros. The zero image (0xF0 zero bytes at 0x24AEE8) therefore has no source here.

## 2. The natural case (L3)
`big_natural.py`: `runs/rsp_vc_in_2232.jsonl` line 1, power-on, real pictures, no memory writes, no state loads. Logs `runs/big_natural_*.txt`.
- Video frame 5013 (poll 2253): 256 rows from 0x0041C8 to 0x2029CF, 1,052,109 bytes changed, all 256 rows equal. Repeated every few ms.
- Control: same inputs in stereo go just as far left (x -353339) and have no multi-row DMA; the game runs on.
- Covered: half of the main pool, audio heap, half of the main thread's stack (its used top survives). Not covered: vectors, game and audio stacks,
  graphics pools, all code, all thread contexts.
- The CPU then **used a picture word as a behavior command**: 0x62936AD5 at 0x800EE05C, index 0x62 into a table of 0x38 functions
  (`cur_obj_update`, 0x80385D08), entry 0, jump to address 0, TLB miss, game thread stopped. The audio thread stopped in
  `seq_channel_layer_decay_release_internal`.
- So input alone gives a CPU call through an index taken from the picture. With the RSP stuck in its loop this cannot show an ending.

**Order of events.** At the list-end read the audio thread runs and the game thread has just been woken inside `display_and_vsync` (6 of 6 triggers,
`big_when.py`). The 256 rows take about 6 ms (3 RCP cycles per 8 bytes in ares). So either the level script command is read after its row is
written, or, as above, the game is already inside the object update.

## 3. What a pixel image can and cannot do
- A drawn pixel has its lowest bit set (19 to 200 exceptions in the 9688 pixels of the reachable lines). So a word made of two pixels is an odd
  number: every pointer, return address or function pointer made of pixels is misaligned and faults. Stacks and contexts are useless targets. (L1)
- Black is 0x0001, and 0x00010001 is a reserved instruction. There is no natural NOP slide. (L1)
- As code: `j 0x8024AFDC` is the pixel pair 0809 2BF7, `j 0x8024B004` is 0809 2C01. Run at the start of `play_mode_normal` they start The End and the
  credits (L2, `big_jump.py`, 2 usable targets in 1346 odd words of `level_update.o`). No 0x0809 or 0x0C09 pixel was found in any saved picture.
- As data for a script interpreter no pointer is needed. That is the next section.

## 4. New target: the current level script command (L2)
The game thread reads the command at `sCurrentCmd` (0x8038BE28) first in every game frame (`level_script.c`, `level_script_execute`). It is a heap
address: 0x800FA3CC in VCUtM, 0x800FA838 in Castle Grounds.
`13 ss FF FF` (SET_REG -1) and then type `02` (EXIT) ss bytes later: the main script ends its loop and runs `JUMP_IF(OP_EQ, -1, script_L2)`
(`levels/scripts.c`). The End is reached. `13 ss 00 19` (level 25) works too; at the moat `13 04 00 22 02 04` loads the last Bowser fight.
Checked in both levels with hand-written commands (`big_script.py control`). The rest of the real script may stay: if only the first
word is replaced, `13 08 FFFF`, `13 0C FFFF` and `13 10 FFFF` (or with 0019) reach The End, 3 of 256 sizes each, in both levels (`big_script.py sizes`). So
**8 aligned bytes are enough: `xxxxxxxx 1308FFFF` at 0x800FA3C8 in VCUtM, `1308FFFF xxxxxxxx` at 0x800FA838 in Castle Grounds.** Written by the CPU
in these tests, not by the RSP. x in the first case is the last word of
the commands already executed; I did not test other values there.

It does not help the big write, because EXIT pops the memory pool state:
- VCUtM: the command, the main script (0x8007E3C8-0x8007E45F) and the top pool state (0x800FACD0) lie so that every address that covers the
  first also covers one of the others or code. 0 of 2,097,152 write addresses are usable (`big_vital.py`). Castle Grounds: 0 as well.
- Real pictures hold no `13xx FFFF` or `13xx 0019` pair (81 pictures, 3.1 million words). 400 real picture rows with a valid first byte put on
  the command: 0 endings (L2).

## 5. Forced tests (all L2)
Timer still running at the end = "alive". RDRAM written through KSEG1, as a DMA does, so the caches keep their lines.

| Test | Image | Addresses | Endings |
|---|---|---|---|
| `big_sweep.py` (vk, real RSP write, trigger that freezes anyway) | real picture / zeros | random | 0 of 1078 / 0 of 553 |
| `big_surv.py` (vk, real RSP write, on the trigger that survives) | picture, zeros, microcode, jump slide | random | 0 of 474; 75 alive |
| `big_real.py` | real pictures | random, VCUtM and moat | 0 of 1400; 166 alive, script untouched in all 166 |
| `big_codeub.py` | **best case**: `j ending` every 8 bytes | random | 0 of 400; 62 alive, script untouched |
| same, `spare` | same | only the 0.75 % that spare scripts, pool states, script engine, threads and stacks | 0 of 1200, all dead |
| `big_layout.py` | **best case**: SET_REG -1 and EXIT every 8 bytes | every row covers the command | 0 of 250 in VCUtM, all dead. At the moat 0 of 50, all dead, then stopped for time |
| `big_exact.py warp` | **best case**: op 0x17 block, zeros around it | a row starts or ends exactly at 0x33B250 | 0 of 258 (86 row numbers, 3 images), all dead |
| `big_exact.py pages` | real pictures | the 64 addresses a handler pixel gives by itself | 0 of 320, all dead |

The warp block is in place after `big_exact.py warp`, but the rows around it also cover thread contexts or code, and the game thread never runs again.
That test used the CPU interpreter, because the recompiler gets stuck on rows of zeros.

**Detection.** The last loop of the ending script is reached only about 370 VIs after the jump. A first version of the scripts looked for that loop after
90 to 200 VIs and would have missed an ending in a run that stayed alive. `ending()` in `big_script.py` now also accepts the two sleeps before it. Rows
marked "all dead" are not affected, and for the others the level script command was checked to be unchanged in every surviving run.

**What survives (L2).** Only writes that stay in the framebuffers (0x390050 up), or that wrap past 24 bits and end below about 0x8B000-0xB6000. The wrap is
ares behaviour and not checked on hardware. Everything that touches live pool memory or code stops the game within a few frames. The instruction
cache (16 KB) and data cache (8 KB) do not help: a game frame runs far more code and data than that, so destroyed lines are fetched at once.

**Vectors.** 0x80000180 is covered only by addresses at or below 0x180 or ones that wrap. No handler pixel gives such an address by itself. The natural writes at 0x0001C8 (0x140 bytes) miss it.

## 6. Smaller stray writes over all natural triggers
`big_catalog2.py`, 208 distinct power-on replays (213 a few minutes later, when the multi-row count was made) of `rsp_poweron.py`, 17 of them alive after 120 video frames (L3).
Below 4 MB: 32 targets in the depth buffer, 3 in the vectors, 3 in the unused gap below 0x5C000, 10 in the main pool, 2 in framebuffers, 2 elsewhere:
- 0x2B8978, code of `bhv_flame_moving_forward_growing_init`. Not used in VCUtM.
- 0x35EFD8, `gObjectPool` slot 225. That run froze for another reason.
- Pool targets 0x16E108 to 0x1B6B18 lie above the pool's left end (0x8015CAC0), so in free memory. The survivor of `runs/rsp_survivor.json` writes
  0x20 bytes at 0x1962D0, in leftover Castle Grounds nodes, 0x29C bytes behind the stale flag model of H-0004. Nothing reads it before the pool is reloaded.
- 0x0D4A08, 0x10CC80, 0x123410, 0x135250 lie in loaded segments. No effect was seen; the exact asset was not looked up.
None hit a pointer the game later used, and none cascaded.

## 7. Feasibility in bits
Attempts: about 2^14 per hour from save states with 4 processes (from 1400 trials in about 16 minutes with 2). Power-on replays: hundreds per hour (rough).

| Route | Bits that must match | Bits steered today | Hours at 2^14 per hour |
|---|---|---|---|
| Big write, code: handler 7 to 8, address inside the sparing set 7, jump pair 30 less 10 for its free place, and still 0 of 1200 with ideal data | 34 or more, no known success | 0 | 2^20 or more |
| Big write, level script | no usable address | - | never |
| Big write, warp block | no surviving case | - | never |
| Single 0x20-byte RESAMPLE state write at 0x33B250: handler 1.5 (101 of 293 picture commands), address 21, data 16 | 38.5 | 0 | 2^24 |
| Same at the script command: handler 1.5, address 21, `13 ss FFFF` at least 24 | 46 | 0 | 2^32 |

The numbers treat pixels as uniform. Real pictures are worse: in 3.76 million exact pixels there is no 0xB250-0xB257 pixel (the low half of the
address) and only 3 of value 0x0017 or 0x0015. **Hopeless by chance.** It would need control over the colour of specific pixels.

## 8. Failed
- Zero image by input: no path found.
- A big write that ends cleanly in VCUtM: the needed colours do not occur in the 17 distinct pictures.
- `big_surv.py` on the vk build is slow and some workers hung; stopped after 525 trials.

## 9. Next experiment
None for the big write. For others: use the script command as a second address target when an address can be steered. The survivors (17 of 208) are the
right base for any steering of the single RESAMPLE write.
