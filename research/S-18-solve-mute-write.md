---
id: S-18
title: Aim the junk write by its pixels. "The End" without Bowser by controller input alone, in the console sound model
level: L4 in the model `cm` (full input files from power-on, unmodified ROM, 11 of the 12 phases of S-16). One emulator core only. The mute write itself stays L2
version: us
status: open, two full files. NOT yet checked by a skeptic
time_saved_estimate: see "Runs". No run of the same kind lived in `cm` before
---
# S-18 Aimed write: stage select and "The End" by input in the console model

2026-12-26, 1:54 PM to about 5 PM. US ROM only (sha1 9bef1128...). Model `cm` of S-16 only (ares, both interpreters, knobs 3=32, 5=5, phase in knob 4).
Time = video frame (VI) from power-on to the frame of the last controller input, about 60 per second. Poll = controller read.
Scripts `scripts/sv_*`, data `runs/sv/`.

## Claim
The pixels that feed the derailed sound task's 32-byte write can be traced back, so that camera and sound can be chosen to make a write that opens the stage select and leaves the game alive in `cm`.
**Disproved if** no list end and sound state of `cm` lets the wanted address come from colours the level has, or no play hits in 4 hours with 6 processes.
**Budget** 4 hours, at most 6 emulator or model processes, 5 GB.

## Result
1. **The plain debug byte is enough.** The task asked for the mute write (32 bytes at 0x32D578 with byte 4 = 0, byte 12 = 0, byte 20 not 0). Behind the movement of `console_run_3` the later derailed tasks end by themselves, so the write at **0x32D588** (byte 4 not 0) works with the sound still on. S-13 and its review saw 0 of 16 for this write, but behind the short setup.
2. **That write is now made by input.** `runs/direct_run_10.json` and `runs/direct_run_11.json` go from power-on to level 25, "The End". No Bowser fight, no RAM write, no earlier save.
3. **The mute write was not made by input.** Its price is about 1,000 times higher (section 2).

The parallel track S-19 (`scripts/sr_*`) had the idea of result 1 on its own and at about the same time. `sv_steer.py` is a copy of its `sr_steer.py`, and `sv_guide.py` uses its camera arithmetic (`sr_cam.py`). The places, the cost function and the hits here are my own.

## Runs
Played by `scripts/cm_play.py` through `scripts/sv_full.py`: fresh process per phase, from power-on, RAM writes, states and hooks blocked.

| File | Derail VI | Debug byte | Menu open (cm 0) | Last input | Phases of S-16 | Other phases |
|---|---|---|---|---|---|---|
| `runs/direct_run_10.json` | 5009 | 0xF3 | 5221 | poll 2410, **VI 5231** (5229 in phase 733) | **11 of 12** (not 366) | 7 of 12: 200, 550, 850, 950, 1200, 1300, 1400 work; 60, 100, 300, 450, 650 do not |
| `runs/direct_run_11.json` | 5003 | 0xA9 | 5215 | poll 2405, **VI 5221** (5219 in phase 733) | **11 of 12** (not 366) | 4 of 12: 200, 450, 1300, 1400 work; 60, 100, 300, 550, 650, 850, 950, 1200 do not |

- Phases of S-16: 0, 8, 15, 23, 30, 1435, 1443, 1450, 1458, 733, 366, 1099. Watched to VI 6100, level 25 and the sound thread still running.
- In phase 366 the glitch reads the other sound buffer (list end 0x1D51B0 instead of 0x1D1FB0), so another part of the picture is read. Run 10 stops there. Run 11 lives there, but writes nothing useful.
- Stereo control (same length, headset not chosen): run 10: 0 of 2 (phases 0, 1435), no write, game goes on. Run 11: 0 of 2, the same.
- **Run 10 is the safer file.** It meets no undefined RSP word in any phase. In run 11 a later task runs 8 undefined words at the phases 30, 1300, 1435, 1443, 1450 and 1458 (VI 5004, `runs/sv/full/direct11.30.txt`). S-16 has no measurement of what a console does with these.
- Picture of run 10 at phase 1435: `runs/sv/pic/direct10.5600.png`, the cake with "The End". The coloured bar and the MEM/BUF numbers are the profiler and debug text, switched on by other bytes of the same write.
- Compared with S-11 (`runs/stagesel_direct_1.json`, last input VI 5190): that file works in the old `rr` setting only. These are 41 and 31 VI later, and work in the console model.
- `runs/direct_run_30.json` is from S-19, not from here.

## 1. Forced test first (L2, research only)
`scripts/sv_force.py runs/console_run_3.json 0`, one play, real blocks of `runs/bs/pool.json`, watched 300 VI after the menu opened:

| Forced at the end of the first task | Menu opens and game lives |
|---|---|
| nothing | no menu, lives |
| 0x32D588, byte 4 not 0 | **3 of 3** |
| 0x32D580, byte 4 = 0 or above 127 | 1 of 2 |
| 0x32D578, audio byte not 0 | 0 of 2 |
| 0x32D578, fits the mute rule | 2 of 2 |

Small numbers. Here the own 2,120-byte write of the run stayed in memory.

## 2. Which pixels feed the write (L1 from the microcode, L2 from the RSP model)
At the list end E the task reads 256 rows. The last row starts at R = E + 0x1FD808 in framebuffer 1 (picture lines 167 to 178) and fills all 4 KB of DMEM. Offsets below are bytes from R.

- The command is the pixels at 0, 2, 4, 6. The handler address is the pixel at 0xC90 + 2 x opcode, low 12 bits.
- **Entries 0x87C, 0x880, 0x884 (a whole RESAMPLE):** the address is a **sum of four pixels**: (p4 p6) + (T1 T2), with T at offset 0xFA0 + 4 x (high byte of p4). It does not depend on the sound state. One step of red in p6 or T2 moves it 0x800, green 0x40, blue 2.
- The output pixel (0xFE2) decides what survives of it. If it ends in 5 to F, the address stays as summed. If it ends in **3**, only the last address byte is replaced by a sound sample. Then the four pixels only have to give the page 0x32D5xx.
- Checked on S-19's place b51b62a2: pixel sum 0x32D5F0, output pixel 0x0883, model writes at 0x32D588 (`sv_t13.py`).
- **Entries 0x944, 0x948 (inside RESAMPLE):** all filter inputs are equal, so output sample k = S x C[k] modulo 65536. S comes from pixels 0xE1C to 0xE38, C[0] and C[1] from four pixels each (0xCB8 to 0xCEA). One brightness step scatters the address. Not walkable.
- **Loop entries (0xA0C, 0x988, 0xA50 ...):** address from 5 to 7 pixels (0xE2C to 0xE38), also scattered.

### Price of the mute write
- Taken as a plain pixel pair, the address never occurs: 0 of 47.5 million words.
- As a sum of independent pixels, the last bits 0x578 to 0x57F need a blue sum of 27 to 30 with a green sum of 21. The walls are grey, brown and green. Estimate 1.7e-9 per cell, against 1.9e-5 for 0x570 to 0x577 (`sv_t9.py`). In 10.5 million cells of S-11's pictures: 0 at 0x578, 4 at 0x570 (`sv_t8.py`).
- With an output pixel ending in 3 the colour does not matter, but bytes 4 and 12 must still be 0. Of 16,984 real writes near the target 15 had fitting data (0.09 %), against about 96 % for the debug byte (S-13).
- The guides tested for it at every candidate cell and met it never.
- So the mute write is not impossible, it is about 1,000 times rarer. Black at 0xC1C (byte 12) and at the read point of the sound data (byte 4) is what it needs.

### The offline model hid two thirds of the useful writes
Earlier searches stopped the RSP model after 30,000 instructions. A RESAMPLE with a grey count pixel (0xFE4) needs more. Same 1,000 pictures, one state, all ends (`sv_t14.py`):

| Limit | Writes of entries 0x87C to 0x890 |
|---|---|
| 30,000 | 203 |
| 100,000 | 540 |
| 400,000 | 644 |

`sv_*` uses 120,000. Whether old searches (S-11, S-13) lost real places by this was not rerun.

## 3. Aimed search
1. **Places** (`sv_guide.py`): the camera is walked so that the colour steps still missing in the four pixels go to 0 at the list ends that `cm` gives often. This needs no RSP model, only pixel sums at all 296 ends. About 113,000 pictures in five processes gave 63 camera places with 23 different pictures, all for the debug byte. The first came within one minute. Each works with all 30 common sound states, at ends 0x1D1FA0 to 0x1D1FE8.
2. **Sound** (`sv_steer.py`): real input behind head 1.14, idle polls at poll 2188, late C-down patterns. States are used here (L2), no RAM write.

| Count | |
|---|---|
| camera and movement cases | 291 |
| sounds played | 13,048 |
| different hits predicted by the model | 47 |
| wrote the byte in the emulator | 45 of 47 |
| menu opened and the game lived, phase 0 | 23 of 47 |
| lived in 8 or more of 12 phases | 8 of 47 |
| lived in 11 of 12 phases | 3 of 47, two different pictures |

3. **Menu** (`sv_join.py`): the presses of `runs/library/stagesel_direct_1.json` (up + right + B, then B + Start two polls later).

## Failures
- First version of `sv_guide.py`: asked for exact last bits even when a sound sample replaces them. 5 processes, 4 minutes, 0 places. Fixed.
- One drawing console died (RDP error). The guide now stops and `sv_loop.py` restarts it.
- `sv_phase.py`, meant to find delays that are stable in all phases: 417 s for one delay, stopped. At delay 13 only 28 of 48 ends agreed, so the delay alone does not decide it.
- About half of the hits that wrote the byte stopped later, because the second or third derailed task did not end. I did not work out why.
- `runs/sv/cand1.json` (3 of 12) and `runs/sv/direct11_9of12.json` (9 of 12) are weaker files.
- No hit in phase 366 in any play.

## Not proven
- **One core.** `cm` is a model built from measurements, not a console. L5 and L6 are missing.
- The steps that find the files use states and offline models. Only the two files themselves are input-only from power-on.
- Most of the 12 phases lie in two small groups (0 to 30 and 1435 to 1458). On other start phases the runs do worse (table, last column).
- The first task also writes a low address in some later task (0x20000, 32 bytes, in run 10). What a real console keeps there was not checked.
- The debug byte needs the CPU to see the write. `cm` models the caches, a console was not tried.

## Next experiment
1. Skeptic review of the two files, then a console test.
2. Phase 366: find a picture that also hits 20 lines lower (list end + 0x3200).
3. The short setup derails about 28 VI sooner (S-11). Try `sv_guide.py` there with its own `cm` sounds: about half of the hits here lived, S-13's test had only 8 plays.

## Files
`scripts/sv_lib.py`, `sv_z.py`, `sv_eval.cpp`, `sv_build.py` (model); `sv_t1.py` to `sv_t15.py`, `sv_dis.py`, `sv_mktrace.py` (analysis); `sv_force.py` (forced test); `sv_guide.py`, `sv_loop.py`, `sv_steer.py`, `sv_join.py`, `sv_full.py`, `sv_pic.py` (search and runs).
Data in `runs/sv/`: `places.*.jsonl`, `hits.*.jsonl`, `cases.*.jsonl`, `force.jsonl`, `full/`, `log/`.
