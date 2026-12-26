---
id: S-20
title: A cleaner glitch write, the sound chip copies its own program
level: L4 in a research build (console sound model cm) for the save flags. L1 for the stage select idea
version: us
status: Save flags done by input (console_run_3). Stage select by program copy disproved for the stored VCUtM pictures (track COPY below). Reviewed, main claims confirmed, corrections in the Review section
time_saved_estimate: none by itself. With the stage select about 97 s against console_run_3
---
# S-20 The program copy write

2026-12-26. US ROM only. Measured from power-on, input only, on `runs/console_run_3.json` (SHA-1 32489e80... when measured; a results table was added to the file later, the inputs are unchanged) with `scripts/glitch_trace_cm.py` and `scripts/glitch_deep_cm.py`; raw data `runs/glitch/cr3_*`, decoders `runs/tmp/imem_check.py`, `runs/tmp/imem_poke.py`.

## What happens at VI 5021 (poll 2314)
1. Pan index -4 (not -1): the delays are 0x8033 left and 0xD19E right. The wipe leaves the last 374 of 739 commands with handler 0.
2. The list is 0x1D0500, 5912 bytes, end 0x1D1C18. The long read leaves picture bytes from 0x3CF420 (end + 0x1FD808) in all of DMEM.
3. The next "command" is two equal words of brown stone pixels, `62D95AD7 62D95AD7`. Number 0x62 picks its handler from DMEM 0x0D4 = 0x5253, so the chip runs 0x250: **`cmd_SAVEBUFF`**, a plain copy from chip to memory.
4. It takes 22 instructions from there to the copy:

| Part | Value | From |
|---|---|---|
| handler | 0x5253 | DMEM 0x0D4 = picture line 173, x 122 |
| target | 0x214718C5 + 0xD95AD7 = 0x2220739C, used as **0x207398** | segment entry DMEM 0x4A8 = line 168, x 164, plus the command word |
| source | 0x1085, used as **0x1080** | DMEM 0x362 = line 174, x 129 |
| length | 0x843, used as **2,120 bytes** | DMEM 0x364 = line 174, x 130 |

5. **Bit 12 of the source is set, so the chip copies its program memory (IMEM), not its data memory.** All 2,120 bytes at 0x80207398 to 0x80207BDF equal the sound program (`rspAspMain`, ROM 0xE7740, RAM 0x8032C740).

So the flags become `2021FFF0`, which is the instruction `addi $1, $1, -0x10`.

## Why it is sturdier
- **The data is always the same.** It does not come from pixels, sounds or leftover registers.
- The target, source and length come from pixels only. The one register used from before the wipe holds a constant ($24 = 0x360, see the review).
- What still has to fit: the list end (0x1D1C18) and which picture is in the buffer.
- Any other list end, picture or handler still misses, so this is sturdier, not safe.

## What is overwritten
- End of `gGfxSPTaskYieldBuffer`, **all of `gSaveBuffer`** (four files, two copies each, and the menu data) and the start of `gGfxSPTaskStack` (0x80207900 to 0x80207BDF).
- Next tasks: 32 bytes at 0x80006B18 (`gZBuffer`, VI 5022) and 32 bytes at 0x5B6318 (VI 5023). The second is above 4 MB: nothing there without the Expansion Pak, unused by the game with it.

## Same trick for the stage select (idea, L1)
The mute and select write of [S-13](S-13-direct-ending.md) needs at 0x8032D578: byte 4 = 0, byte 12 = 0, byte 20 not 0. **17 of 492 places in the program have that** (source 0x10B0, 0x1128, 0x1148, 0x1218, 0x1258, 0x1290, 0x12D0, 0x1448, 0x14B0, 0x1620, 0x18B8, 0x1BD8, 0x1EA8, 0x1EC8, 0x1F10, 0x1F38, 0x1F60; more if the copy starts earlier).
- Good: the data needs no luck, only source and target must fit together, and both are single pixel values.
- Risk: a long copy destroys what is around the byte. Below it is `rspAspMain` itself in RAM, which gets **the same bytes back** if source and target line up at 0x8032C740 + (source - 0x1080), but then nothing changes at the debug byte either. Above it are the frame buffer index, controllers and `gGlobalTimer`. A short copy is better.
- **First test (cheap):** force the copy in cm for each of the 17 sources and lengths 0x20 to 0x100 and see which open the select and live.
- **Disproved if** no source and length pair lives, or pixels that give target, source, length and handler together cannot be reached.

---
## Track COPY (2026-12-26, 2:12 PM to 5:45 PM): the stage select by a program copy
Scripts `scripts/pc_*`, data `runs/pc/`. Not reviewed by a skeptic. No input file came out of this.

**Answer: the write works when forced (L2), but the pictures we have cannot make it (offline, L1). The idea is disproved for this scenery, by the second half of the condition above.**

### 1. Offline model (L1, checked against stored plays)
Handler, target, source and length follow from the picture and the list end alone (`pc_scan.cpp`, `pc_lib.py`).
- console_run_3 (picture ef9bb79a, end 0x1D1C18): target 0x207398, source 0x1085, length 0x843, handler 0x5253. Exact.
- `pc_check.py`: 182 of 182 stored plays with a kept picture and this handler give the logged write (cs 127, rf 55). Not checked: plays whose picture was not kept (cs 33, fast 1,402, rf 21), and no sr or sv play qualified.
- **Correction to older pages:** nine older flag pictures (278d799e, a9fc2c49 and others, ends 0x1D1E10 and 0x1D1E20) are program copies too: source 0x5251, 6 rows of 528 bytes, target 0x207398.
- Only one pixel command runs per task: after the copy the program takes its normal way out (`cmd_SPNOOP`, then BREAK). Several copies in one task are not possible on this path (L1). Later derailed tasks can copy again.

### 2. Which copies open the select and live (L2, forced in cm, phase 0, movement of console_run_3)
| Start | Fits | Select and alive |
|---|---|---|
| 0x32D588 | 8 or 72 bytes, debug byte not 0 | 9 of 9 |
| 0x32D580 | reset byte not 0 | 0 of 3 |
| 0x32D578 | reset byte 0, 24 or 72 bytes | 13 of 13 |
| 0x32D578 | reset byte not 0 | 0 of 13 |
| 0x32D578 | reset byte 0, but 2,056 bytes | 0 of 1 |
| 0x32D570 | audio and reset byte 0 | 2 of 10 (sources 0x1210, 0x1F58) |
| 0x32D568, 0x32D560 | any | 0 of 32, 0 of 30 |
| long copies from 0x32A4A0, 0x32C630, 0x32CD28 ... | any | 0 |
| nothing, or the write taken back | control | no select, alive |

- The "17 sources" above are not the right rule. In this play the sound does not have to be switched off. What counts: reset byte exactly 0, debug byte not 0, and nothing written to 0x32D560-0x32D56F (handler and task pointers).
- One movement and one phase only. S-13 needed the mute in other plays.
- Copies with a data memory (DMEM) source were not forced. They have the same target sum, so section 3 applies to them.

### 3. Do real pictures get there? (offline)
- Scanned: 601,846 + 20,686 + 37 stored pictures at all list ends 0x1D1A00-0x1D25F8 and 0x1D4F00-0x1D58F8: 8,180,652 copies.
- 23,073 cover the debug byte. **None starts at 0x32D578, 0x32D580 or 0x32D588.** 25 start at 0x32D568, all 1,312 bytes or longer. All that cover the byte are long, and long ones freeze.
- Reason: the low half of the target is the sum of two pixels. Among sampled pixels the chance is 8e-4 for 0xD568, 2e-5 for 0xD570, 1.5e-9 for 0xD578 and 0 for 0xD580 and 0xD588. Grey stone has about as much blue as green; the orange wood does not help.
- So no guided search was run for this target.

### 4. Other ways to "The End" with a program copy
- The level script block of S-13 point 2 is covered by 3 copies, `eval_script_op` by none. Every copy over the places listed in `pc_list7.py` that holds program bytes is longer than 256 bytes.
- **Emulator screening** (`pc_code.py`, forced, recompiler core of S-13, NOT cm, one moment: VI 5060): 33,006 different program copies. **0 "The End", 0 stage select.** 16,748 go on to Castle Grounds, 45 stay in VCUtM alive, 16,213 stop.
- They are: all 15,079 short copies (up to 512 bytes) into code, data and pools, all 7,632 over the other ending targets, 2,048 made-up shifts over the level update code, and 18,314 of the 120,000 most frequent copies (of 226,357).
- Controls: debug byte set gives the select, `eval_script_op` returning 1 gives "The End", an endless loop stops, nothing written goes to Castle Grounds.
- Only level, select, ending and survival were looked at. Another useful effect would have been missed.

### 5. Other handlers
803 pictures, 60 ends, 6 sound states in the full model (`pc_hand.py`). Writes whose address follows from pixels come only from `cmd_SAVEBUFF` and from `cmd_RESAMPLE` (entries 0x880, 0x884). `cmd_LOADBUFF`, `cmd_SEGMENT`, `cmd_SETLOOP` and `cmd_DMEMMOVE` write no main memory and end the task (L1). RESAMPLE can change its saved address by its own output, so the colour limit of section 3 does not hold for it. Track sr uses it and has input plays that open the select; that is its result, not this one's.

### 6. Save flags, short note (offline, plus logs of track cs)
- 29 of the program's places give usable flags (key 2 or door, drained moat, under 50 stars). Fewest stars: 21. console_run_3 has 39.
- Real copies with fewer stars exist only at list ends never seen in cm: 27 stars (pictures e2ba9166, 661a2f36, 28ec34fd, ends 0x1D5228, 0x1D4FA8, 0x1D5830), 36 stars (83ea7d08, 0x1D5530). No use now.
- List end 0x1D1C18 also comes up at phase 366. Best in `runs/cs/hits.*.jsonl`: picture 2e1627e4 with flags 2021fff0 at 7 of the tested phases (0, 15, 30, 733, 1099, 1435, 1450; not 366), and another play of it at 5 (0, 30, 366, 1099, 1450). These are not scores over the 12 phases. For the extra cartridge clock see S-17; nothing new was tested here.

### Failures and corrections
- **The first screening was wrong about survival.** Its alive limit was 24 VI, shorter than a normal level load, so even a play with nothing written read as "stops". It had run about 12,000 cases without a control. Found when almost every harmless short copy "stopped". Logs moved to `runs/pc/void24/`, limit now 90 VI, everything except the freezes in VCUtM was run again. Of those 6,472 freezes a fixed sample of 400 was repeated: 400 of 400 still freeze. The other 6,072 count as "stops" on that basis.
- The first forced list (2,048 cases) was too slow in cm and was replaced by samples. The 755 sources of `list.h` were not run.
- `pc_cost.cpp` (guide for a search) was built and never used.

### Not proven
- That no other scenery has the colours. Only stored pictures of VCUtM were scanned.
- That a copy which does nothing at VI 5060 does nothing at other moments or in cm.

### Next
Leave the program copy for the stage select. Use RESAMPLE (track sr). Come back only with a picture source with strong blue and little green.

---
## Review (skeptic, 2026-12-26, 5:39 to 6:15 PM)
Own scripts `verify/pr_trace.py` (input only), `pr_force.py` (forced, L2), `pr_model.py`, `pr_plays.py`, `pr_colour2.py`, `pr_look*.py`; logs `runs/pr_review/`. All replays from power-on in cm (a changed research emulator).

**Verdict: the mechanism stands. Track COPY stands, with the corrections below. There is no input file and no 12-phase score for a stage select by program copy. "The End" was not shown by this route.**

### The program copy of console_run_3 (upper half of the page)
- **Upheld, by input alone from power-on in cm.** Keep the words "in a research build": S-16 itself says that runs in this changed core are no L4 proof. At VI 5021 one DMA writes 2,120 bytes to 0x207398, source 0x1080. All bytes equal the live program memory at that moment, ROM 0xE7740 and RAM 0x32C740. In 0x207000-0x207CFF nothing outside the copy changed in that frame. The side writes at 0x6B18 and 0x5B6318 are there too.
- **Phases (played to VI 5300, not to the end): 11 of 12** give the same copy and the flags 2021fff0. Phase 366 misses: list end 0x1D4E18, no write, still in VCUtM at VI 5300. This is the S-16 list, where nine phases lie close together. The even grid of S-15-17-review (9 of 15) is the better measure.
- **Pixel sources upheld:** all five places (the command word is the fifth) hold the stated values in the picture, and the whole data memory equals the picture row (0 of 4,096 bytes differ).
- **"No register from before the wipe is used" is not exact.** The reads of source and length go through `$24`, set to 0x360 at the start of the task (program 0x080). It is a constant and was intact, so the result does not change. List end and long read do depend on older registers.
- **17 offsets: upheld** against the real program memory (17 of 492, same list). `imem_check.py` used ROM bytes above 0x1EA0, where the chip really holds live variables. The five offsets there fit anyway in this play, but they are not constant data.
- The rule behind the 17 is too strict, as the track says.

### Can a console do it?
A public source says yes for the basic operation. Accu64 tests 393 and 1106 (`docs/rsp.md`, `docs/qualification/rsp-dma.md`, github.com/rcombs/Accu64) let the running RSP queue a 2 KiB write from IMEM to RDRAM. Both are reported as passed on an NTSC console, 1106 on two cold boots. n64brew (RSP Interface page) documents bit 12 as the IMEM bank. Not covered: source bytes that include the loop being executed, and this exact task. Read through a page summary, not run by us.

### Track COPY
- **Force test upheld and wider (L2):** own plays, 3 movements (console_run_3, direct_run_30, direct_run_12), console_run_3 also at phases 30 and 733. Select and alive 200 VI later:

| Start, bytes | Condition | Select and alive |
|---|---|---|
| 0x32D588, 8 | debug not 0 | 29 of 29 |
| 0x32D588, 8 | debug 0 | 0 of 21, alive |
| 0x32D580, 16 | reset 0, debug not 0 (**new, not tested by the track**) | 20 of 20 |
| 0x32D580, 16 | reset not 0 | 0 of 24 |
| 0x32D578, 24 | reset 0, debug not 0, sound byte 0 / not 0 | 26 of 26 / 27 of 27 |
| 0x32D578, 24 | reset not 0 | 0 of 55 |
| 0x32D568, 40 | any | 0 of 22 |

- **Pixel model upheld:** my own version gives the same copies for 1,500 pictures (16,515 copies, 0 different) and for all checkable plays of cs and rf (207 by now). These are only 33 different pairs of picture and list end.
- **Totals upheld:** 8,180,652 copies, 23,073 over the debug byte, smallest 1,312 bytes, none at 0x32D578, 580 or 588.
- **Colour limit upheld** for lines 167-199 of all 21,465 kept `fast` pictures: no pair for 0xD580 or 0xD588. With whole pictures such pairs exist, so the limit holds only for these lines and stored pictures.
- **Screening count upheld:** 33,006 cases, 0 endings, 0 selects. 5,720 stops rest on the sample of 400, not 6,072 (the others were run again in later lists).
- **"Only SAVEBUFF and RESAMPLE write to pixel-chosen addresses" is wrong.** The track's own `runs/pc/hand.json` lists other entries (0x4A0, 0xB10, 0xB54, 0xBA0, 0xC1C, 0xC24 ...) whose address is the same in all 6 sound states. They are rare, 6 to 30 rows each against 6,288. The script also drops entries without one common offset.
- Save flags: the two plays exist in the logs. Their played picture is 88c8ba59; 2e1627e4 is the wanted one.

### Not checked
The screening itself (recounted only, not repeated in cm), the RESAMPLE plays of track sr, copies with a data memory source, 8 MB, a second core, a console. No stereo control of my own.
