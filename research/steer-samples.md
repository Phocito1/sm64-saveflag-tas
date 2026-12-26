# Steering the derailed audio RSP with sound samples (strategy 1)

US ROM (SHA-1 9bef1128717f958171a4afac3ed78ee2bb4e86ce), 2026-12-25. Belongs to H-0001 and H-0003. Engine: ares v148 headless (one emulator
family), "vk" = build with real pictures. Offline work: our own RSP interpreter. The `skeptic` agent was not run.

## Answer
- **Verdict: dead as a way to start the ending.** The mechanism works with chosen samples (L2), but real samples need about 33 bits of luck
  (address 23, data 10 at best) and the player controls far fewer, at about 500 triggers per hour. No clean hit in 8.7 million offline runs.
- New and useful to other strategies: **trigger 11 of `runs/mov_vc_trigger_list.json` survives with real pictures, input only from power-on (L3).**
  Its third bad audio task is steered by sound samples, not by the picture, and the game goes on.

## 1. What survives with real pictures (L3)
`scripts/smp_vk_follow.py 11 600`, two runs, identical logs `runs/smp/vk11a.txt` and `vk11b.txt`. No memory writes, no state loads.
Game running 600 VIs later, Mario has fallen out of VCUtM (level 18) and is outside the castle (level 16). Stereo control with the same input except
menu polls 151-181 (`vk11_stereo10.txt`, `vk11_stereo12.txt`): same Mario positions, no oversized command, no long DMA.

| VI | Task | What happens (pan index -2, pan shift 0x8033) |
|---|---|---|
| 5014 | 9416 | note starts, CLEARBUFF wipes DMEM, one list-end read, one harmless write to 0x6b18 |
| 5015 | 9418 | pan held: LOADBUFF and SAVEBUFF of 0x8033 move only 9 rows of 0x38 bytes, because the DMA length field is 12 bits. Nothing breaks |
| 5016 | 9420 | pan returns to normal: DMEMMOVE count 0x80ed smears DMEM with samples. 10 writes to 0xe5e0, 1 to 0x1962d0, normal BREAK |
| 5017 | 9422 | held on a second note, nothing breaks |

## 2. Which DMEM bytes come from samples
Pan shift P, previous shift Q, update length L (0x100 to 0x120). Sources: `synthesis.c:1350-1407`, `rsp/audio.s`; checked by running the microcode.

| Case | First oversized command | DMEM afterwards |
|---|---|---|
| A. note just started, P >= 0x1000 | CLEARBUFF P (`synthesis.c:1397`) | **all zero. No sample byte anywhere.** This is the first derail in all 22 known input triggers (`runs/smp/grab_*.txt`) |
| B. as A, but the 0x110-byte DMEMMOVE before it lands on something | DMEMMOVE to (0x7c0 + P) & 0xfff | dispatch table: indexes -12, -32, -52, -72, -92, -112. Command chunk (some also segment table): -16, -18, -36, -38, -56, -58, -76, -78, -96, -116 |
| C. note already playing, count < 0x8000 | RESAMPLE | overrun feeds on its own output: normally decays to zero, or saturates. The state address (0xfd0) is two neighbouring samples, 0 most often |
| D. note already playing, count >= 0x8000 | DMEMMOVE (TEMP to NOTE_PAN_TEMP) | the 0x200 bytes of TEMP repeat through all of DMEM: raw samples before the volume is applied |
| E. pan held | LOADBUFF Q from panSamplesBuffer | contents of the notes' synthesis buffers. Harmless for -2, -22, -82, -102, -122 (few short rows) |
| F. pan returns to normal | DMEMMOVE with count L - Q | as D, repeat distance 0x200 + (Q & 0xfff). For index -2, 3739 of 4096 bytes come from TEMP |

In D and F everything asked about is sample data: address at 0xfd0, saved data at 0xf90, dispatch table, segment bases, command chunk.

**Moving all real SAVEBUFFs with one segment base: does not work.** The base has to change while the dispatch table stays intact. Only indexes -16, -36
and -56 in case B do that. The bytes that land on the base are samples 15, 11 or 6 of a note whose volume starts at 1 of 65536
(`synthesis.c:1420`), so each is 00 or ff. That moves writes by at most about 0x10000; 0x33B250 is more than 0x130000 above the
highest normal write. (L1.) In D and F the base and the table are destroyed together.

The SAVEBUFF overflow in RDRAM (about 0x2e00 bytes at most without a derail) only reaches note buffers and the reverb ring (`heap.c:1314-1400`). (L1)

## 3. Offline model
`scripts/smp/rsp_core.hpp` runs the real microcode. Checks: every RSP DMA of 66 normal and one derailed task equal to ares
(`runs/smp_check_idx1.txt`), and all four tasks of section 1 (`scripts/smp_show11.py`, 891, 612, 955 and 626 DMAs). `scripts/smp/enum.cpp` rebuilds the note's commands; it
reproduces the game's own command group exactly for all 32 captured tasks.
Sounds: the 141 distinct samples of the 11 banks of the sound player, 2,350,030 decoded positions (`scripts/smp_export.py`).
"Clean" = ends at BREAK or at the list-end read, and at most 0x1000 bytes written to unusual addresses in RDRAM.
"Window" = a write starting at 0x33B238, 240, 248 or 250. The runs marked random draw sample, position, pitch, volume, chunk slot (40), and base task (32).

| Run | Runs | Clean | Clean writes at 0x300000-0x37ffff | Clean in 0x33b000-0x33b7ff | Clean window hits | Ending |
|---|---|---|---|---|---|---|
| **Exhaustive**: task 9420 (F, index -2), every sample, every position, pitch at its upper limit, one slot (`X_0..3.txt`) | 2,350,030 | 363,870 | 3529 | 7 | 0 | 0 |
| Random, F, index -2 (`C_rel2.txt`) | 1,218,360 | 142,686 | 1090 | 2 | 0 | 0 |
| Random, C and D, 128 indexes (`C_run.txt`) | 1,045,600 | 761,245 | 1068 | 3 | 0 | 0 |
| Random, E, F and changes between bad indexes (`C_later.txt`) | 1,387,920 | 252,049 | 933 | 0 | 0 | 0 |
| Random, B, 16 indexes (`C_init.txt`) | 2,711,360 | 30,064 | 597 | 0 | 0 | 0 |

- Pitch at its limit is the natural case for many far sounds: the frequency grows with distance without a bound (`external.c:1266-1281`) and is cut at 3.99993
  (`synthesis.c:721`). Sounds with constant frequency or low tuning are covered only by the random runs.
- Dirty hits exist and mean nothing: 49 logged runs touched the window and 23 left 0x24AEE8-0x24AFD7 all zero (2.6 million earlier runs,
  `L_*.txt`, included), always as part of hundreds to thousands of writes over RDRAM. None gave a payload in the window.
- Most stray writes go to a few low addresses (0, 0x7c8, 0x7d0, 0x4000), many of them pointers that are only 16 bits wide.

## 4. Feasibility in bits (from the exhaustive pass)
| | Value |
|---|---|
| Address: clean write that starts at one of 4 places | 3529 / 2,350,030 / 65536 x 4 = 9e-8, **23.4 bits** |
| Data `0000.. xxxx 0017/0015 tttt` | 761 of 739,567 clean writes, **9.9 bits**. Optimistic: measured at all addresses. Random data would be about 16 |
| Needed | **about 33 bits**, 1 in 10^10 |
| Controlled | sound (about 4 bits), moment (about 5), chunk slot (5.3), other notes (2 or 3), distance through pitch (up to about 10): **17 to 27 bits**. Estimate, L0 |
| Attempts | measured 21 triggers in 2.5 minutes with 4 processes, about 500 per hour (2^9). Only 1 of 21 survived the first derail |
| Result | about 5e-8 expected hits per hour. **Hopeless.** Even offline at 5000 runs per second one hit takes about 600 hours, and input would then have to meet that exact state |

The zero write at 0x24AEE8 is worse: the start and the length must both be exact, and no clean run wrote anywhere in 0x24AEC0-0x24AEFF.

## 5. Forced test of the mechanism (L2)
`scripts/smp_design.py` works out what TEMP would have to hold; `scripts/smp_design_test.py force 2400` replays trigger 11 from power-on by input, then
replaces one RESAMPLE command of task 9420 by a load of those 512 bytes (RDRAM write, so L2). The game's own DMEMMOVE smears them, the RSP
dispatches a SAVEBUFF made of samples, writes `00000017 00010000` to 0x33B250 and stops normally. Next game frame: credits warp, `gCurrCreditsEntry` set,
level 16, Peach cutscene (action 0x1918), still running 2400 VIs later. Without the write (`control`) the game just goes on.
It needs 50 exact bytes (400 bits) in this layout; other layouts need fewer, which is what section 3 measures.

## 6. Limits
- One emulator family. Smear and dispatch use only documented DMA, but trigger 11 first needs a lucky picture command in task 9416.
- Sounds whose pan was bad were rebuilt one note at a time; other notes come from the 32 captured tasks.
- Runs over 250,000 instructions or 700 DMAs were cut off and count as not clean.
- Two-part resampling (pitch above 2) is modelled as one continuous piece.

## 7. Next
1. Do not search samples for a direct write.
2. Use trigger 11 as the base case for other strategies: its first derail runs one picture command and the game provably goes on.
3. Index -2 can be held without damage once the first task is survived, and each return to normal gives another derail. Several derails in one run are
   therefore possible. Worth measuring: how many index -2 triggers survive, and whether the sample smear can start a second long read of memory the player controls.
