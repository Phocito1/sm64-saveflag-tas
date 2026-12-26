# Natural headset triggers with real pictures

US ROM (SHA-1 9bef1128717f958171a4afac3ed78ee2bb4e86ce). Emulator: headless ares v148 with paraLLEl-RDP ("vk build",
`scripts/rsp_vk.py`), unless "plain build" (nothing is drawn, framebuffers are wrong) is stated. One emulator family only.
Follows [rsp-derail-analysis.md](rsp-derail-analysis.md) and [natural-trigger.md](natural-trigger.md). `R` = the row = address the
first picture command is read from. Lines and x are in framebuffer 1 (0x3B5000, 320 x 240, 16 bit). No run is timed here.

The `skeptic` agent was not run on this file.

## Short answer
- The two given triggers (`runs/trigger_natural.json`, `runs/mov_trig_idx1.json`) sync from power-on, derail on real pictures and then
  **hang** in a later sound task. (L3)
- **Survival by input alone exists.** `runs/rsp_survivor.json` (VCUtM, 5 of 5 replays) and 17 more in
  `runs/rsp_vc_survivors.jsonl` (each 2 of 2 replays) keep running, checked for 120 video frames, the first one for 900. (L3)
- No natural picture gave a useful write. None landed in 0x33B000-0x33B3FF.
- With **six chosen pixels** on `rsp_survivor.json`, the unmodified microcode writes the payload to 0x8033B250, the credits entry is
  set in the same video frame, the ending cutscene starts and the game runs on. (L2: pixels poked)
- About 41 bits of picture must match. In 218 real pictures one of the needed colours never appeared, so searching pictures at
  random is not a way to get there.

## 1. The given triggers, from power-on
Input only, no state loads, no memory writes. Hooks only read. (L3 for what happens in this build.)

| movie | first derailed task | what the picture did | end |
|---|---|---|---|
| `trigger_natural.json` (moat) | vi 5387, list end 0x1d0ee8, R 0x3ce6f0, line 162 x 248 | command 52db529b 5add5adb, handler pixel 0x631f: no write, clean BREAK | hang, timer 2487 |
| `mov_trig_idx1.json` (VCUtM) | list end 0x1d1fc8, R 0x3cf7d0, line 169 x 168 | command 52515a51 52515a51, handler pixel 0x6b5b: writes 0x6b58, clean BREAK | hang, timer 2314 |
| `rsp_survivor.json` (VCUtM) | list end 0x1d21f8, R 0x3cfa00, line 170 x 128 | command 7b9d739d 739d735b, handler pixel 0x6b1b: writes 0x20 bytes to 0x6b18, clean BREAK | **runs on** |

- The moat trigger syncs the same in both builds. In the plain build the game "kept running" only because the row is black there.
- The RSP reads the picture that was in framebuffer 1 at the start of that video frame, so an older picture than the one being drawn.
- Survivor: replayed five times from power-on, always alive with the same DMAs; longest run 900 video frames after the derail, level
  then 16, so Mario had left VCUtM (`runs/rsp_surv_nt.txt`, `rsp_surv_tr.txt`).
- `rsp_poweron.py` on 23 VCUtM triggers of the movement search: 22 derail, 1 survives. (L3 each, one replay;
  `runs/rsp_pictures/po.jsonl`)

**More triggers.** `scripts/rsp_vc_farm.py` (search, tries start from a state at movie poll 2190) gave 195 different derailing inputs.
All 195 were then replayed from power-on without state loads (`runs/rsp_vc_all.jsonl` -> `runs/rsp_pictures/all.jsonl`):
- 195 of 195 derail, **17 of 195 survive (9%)**. The 17 were replayed again: 17 of 17 alive (`again.jsonl`). (L3)
- 111 different first commands, 52 different list ends. So pictures in VCUtM vary a lot, unlike the moat.
- Last task seen when the game stopped: first derailed task 28, second 94, third 42, later 14.
- **The state-load search does not predict survival.** Of 22 runs alive in the search, 9 were alive from power-on; of 173 that hung, 8
  were alive. Only 83 of 195 had the same list end and first command. The result depends on small timing differences. Expect a
  console to differ from this emulator too.

## 2. Why most triggers hang
1. First derailed task: the note has just started, so the A_INIT branch runs CLEARBUFF with panShift bytes
   (`synthesis.c:1393-1397`). DMEM is zero, there is no write to address 0, and the list-end read follows. (L3)
2. Next task: `prevHeadsetPanRight` is not 0, so the other branch runs (`synthesis.c:1371-1392`): LOADBUFF of prevPanShift bytes from
   the note's `panSamplesBuffer`. This second derail cannot be avoided unless the note ends or restarts. (L1, seen in every trace)
   - Pan index -1 or -3 (0x3f80, 0x3f7e): the SP length format makes this 4 rows of 0xf80 bytes. All of DMEM, also the dispatch
     table, is replaced by what lies after the buffer. Usual end: endless out-of-range reads. (L3)
   - Pan index -2 (0x8033): only 9 rows of 0x38 bytes. Milder. This is the survivor's case. (L3)
   - Index -2 is not required: survivors also occur at about -1, -3, -4 and -6 or below (index estimated from Mario's
     world x, so approximate).
3. What LOADBUFF brings in: DMEM = RDRAM[P+0x2e00 .. P+0x3dff], P = the note's panSamplesBuffer; dispatch table from P+0x3850,
   next command from P+0x3bc0. In our dumps this is the right reverb ring buffer (0x1da600-0x1dbdff, pointer read from
   `gSynthesisReverb`), so an echo of recent sound. For a later note (P 0x1d83c0, moat trigger) the command comes from sample DMA
   slot 0 (0x1dbe00, `sSampleDmas`), which is raw ROM sample data. (L2, read from the dumps)

## 3. Pixel conditions for a clean BREAK
Test: 1024 handler addresses x 9 row fills, pixels poked, plain build (`scripts/rsp_targets.py`, `runs/rsp_targets_idx1.json`, L2).
The handler is the pixel at R + 0xC90 + 2 x op, op = (first pixel >> 8) & 0x7F. Its low 12 bits, low two cleared, are the target.
- About 81% of targets end the task. 192 of 1024 end with no further DMA.
- **Clean in every fill:** 044-048, 054-058, 118-120, 134-138, 1d8-20c, 238-254, 268, 274-af8, b00-e94.
- **Never clean:** 000, 008-040, 04c-050, 05c-06c, 090-0dc, 0e8-104, 124-130, 13c-154, 1a0-1d4 and nearly all from e98 up.
- As a colour (RGB 5551): bad if R is even and G is below about 8, or R is odd and G is 26 or more. Most other colours are clean.
- **Check on natural pictures** (the 195 power-on replays, 5 without a readable command): predicted clean 164, all 164 went on to a
  later task; predicted not clean 26, of which 23 stopped in that task. (L3 observations)
- This covers only the first derailed task. Survival also needs the later ones, see section 2: 167 of 195 pass the first, 17 survive.

**Flat colours** (`scripts/rsp_flat.py`, `runs/rsp_flat.json`, `rsp_flat_stats.py`): lines from the row on filled with one value, all
32768 odd values, moat trigger, plain build, two video frames watched, pixels poked. (L2)
- 26349 of 32768 end the task (80%), 6146 of them with no further DMA.
- Safe: **R even with G 10 to 31, or R odd with G 0 to 25** (100% each; G in 0-31). Even R with G 0-6 or odd R with G 27-31 mostly
  fails. "Fails" means not ended within the two frames watched; some may end later.
- **Black (0x0001) and white (0xffff) both fail.** Middle grey 16,16,16 ends with no further DMA. Pure red ends, with a write to 0xcc8.
- No flat colour writes to 0x33B200-0x33B25F. 1090 write between 0x8000 and 4 MB.

Where the write address comes from:

| source | targets |
|---|---|
| segment base + second command word (two pixel pairs) | 250-254 (SAVEBUFF), 46c-49c, 708-740, 878-880, b34-b38 |
| **pixel pair at R + 0xC50, used directly; data = pixels from R + 0xC10** | **ad4-af8, b00-b14 (RESAMPLE state save)** |
| the handler pixel itself, sign extended, so only the lowest 32 KB or out of range | 274-278, 6f0, 860, b18-b1c, b50-e08 |
| constants or registers | most of 4a0-6ec, 744-85c, 888-ad0, b3c-b4c |

## 4. The target 0x8033B250, counted in pixels
`scripts/rsp_six.py`: survivor replayed from power-on, state saved one video frame before the read, **six pixels poked**, then nothing
else. (L2, `runs/rsp_pictures/six.txt`)

| pixel | where | value used |
|---|---|---|
| handler | R + 0xC90 + 2 x op | target ae8 to b14 (12 of 1024 work; ad4-ae0 store wrong data, ae4 stores the right data but the game stops) |
| address high | R + 0xC50 | low byte 0x33 |
| address low | R + 0xC52 | 0xB250-0xB257 |
| data | R + 0xC10, 0xC12, 0xC14 | anything, 0x0017, 0x0001-0x7fff |

- Result for these 12 handlers: the write lands, `gCurrCreditsEntry` is set in that frame, level 16, Mario's action is 0x1918
  (`ACT_END_PEACH_CUTSCENE`), game still running after 400 video frames. Picture: `runs/rsp_pictures/six_b0c.png`.
- The same poke without the 0x0017 pixel: the game stops.
- Bits: handler 6.4 (12 of 1024), address high 7, address low 13, data 14 (0x0017, or 0x0015 which `payload-analysis.md` also lists;
  0x0015 not tried here), timer 1. The lowest pixel bit is taken as 1, true for 99.6% of the pixels seen. Total about **41 bits**.
- As colours (R G B, 0-31): handler R odd with G 11 and B 20 or more, or G 12 and B 10 or less. Address high: B 25, G a multiple of 4,
  any R. Address low: R 22, G 9, B 8-11 (dull red). Data: R 0, G 0, B 10 or 11 (dark navy). Timer: R below 16.
- One flat colour cannot do it, since the two address pixels must differ.

How often real pictures hold these values (`scripts/rsp_colours.py`, 218 power-on pictures at the moment of the read, 16.7 million
pixels, any place on screen):

| pixel | share of pixels |
|---|---|
| handler | 8.9e-4 |
| address high | 1.7e-4 |
| address low | **0 found** (so below about 1.8e-7) |
| data | 1.8e-7 (3 pixels) |
| timer | 0.91 |

Never more than two of the four hard conditions held together at any position. If the pixels were independent, the chance per trigger
is below about 5e-21. They are not independent, so this is a scale, not a probability.

## 5. What is on screen, and what changes it
- Moat: brick wall at lines 161-165. HUD (lines 0-60) and camera icon (about lines 205-220) are not in the row.
- VCUtM: close grey and green-brown stone, dark seams, sometimes an orange post.
- 463 button variants of the moat trigger (state loads, L2; `scripts/rsp_moat_buttons.py`): L and the D-pad do nothing. START, C-up
  before poll 2424, and releasing R for long stop the trigger. C-down, C-left, C-right from poll 2419 change the list end through their
  click sound, so R moves in 4-pixel steps. Releasing R for one poll turns the camera (sky, water).
- 347 runs of `scripts/rsp_moat_left.py` (state loads): almost always the same far position and the same picture command.
- Not tested: fades, dialog, camera zoom, water level.

## 6. Ranking
| rank | way | numbers | view |
|---|---|---|---|
| 1 | Safe exit, then retrigger | 17 of 195 natural triggers survive, 167 of 195 pass the first derailed task | Works now (L3). Gives repeated tries in one run, not a payload |
| 2 | Follow-up task fed from the sound buffer (section 2) | 167 of 195 triggers reach a second derailed task; command and dispatch table are then sound samples | Not a picture problem. The best lead from this work (L0 as a plan) |
| 3 | RESAMPLE state save from the picture | about 41 bits, 6 pixels; proven with poked pixels (L2) | Not by chance. Needs a scene with dull red and dark navy at fixed distances on one or two lines |
| 4 | SAVEBUFF from the picture | about 53 bits (handler 9, address 21, count 8, data 15; estimate, not tested) | Worse than 3 |
| 5 | Reload of the list pointer from the picture | pointer 21 or more bits, plus two handlers and data | Worse than 3 |

Next experiment: for the survivors, log which sample DMA slot or reverb part feeds the second derailed task, and test which sounds
change it.

## 7. Failures and limits
- 347 moat runs (state loads): none survived. 463 button variants: none survived.
- No natural write was useful. Natural writes below 4 MB went to 0x6b18, 0x6b58, 0x7b58, 0x135250, 0xd4a08, 0x35efd8, 0x28bd28 and
  similar places.
- "Alive" in the plain build, or after a state load, is not evidence (section 1).
- One emulator family. RDP timing, RSP reads beyond 4 MB and the hidden pixel bit are not checked against a console.
- The 218 pictures are nearly all VCUtM. Other levels may hold other colours.
