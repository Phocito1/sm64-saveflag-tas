# Payload analysis: smallest write that starts the ending (US)

2026-12-25. **Everything here was forced from outside (save states, RDRAM writes, edited audio command lists). Highest level: L2.
No input produces any of these writes yet.** Engine: headless ares v148, no picture, so "ending" means memory state: Mario action,
`gCurrCreditsEntry`, and the level script command. "The End" = the script sits in the last loop of `level_ending_entry`
(`levels/ending/script.c`, L1: `SLEEP(1), JUMP`). Start: `runs/castle_headset.json` + 60 VIs, Castle Grounds, fresh file, no input after the write.
Times are video frames (VI, about 60/s) after the write.

## Answer
**Eight aligned bytes at `0x8033B250`: `xxxx 0017 tttt xxxx`** (t = 1 up, x = anything). Next game frame the game itself runs the
credits warp. No player data is needed: matching blocks already lie in RDRAM and pass through DMEM in normal play.

| Halfword | Variable (`level_update.c:165-168`) | Value |
|---|---|---|
| B250 | `D_80339EE0` | any |
| B252 | `sDelayedWarpOp` | 0x0017 `WARP_OP_CREDITS_START`, or 0x0015 `WARP_OP_CREDITS_END` |
| B254 | `sDelayedWarpTimer` | 1 to 32767: game frames (30/s) until it fires. 0 or negative does not fire in useful time |
| B256 | `sSourceWarpNodeId` | any, not read for these two ops |

Code: `initiate_delayed_warp`, `level_update.c:823` (test and countdown), `:841` (0x15), `:851` (0x17). `play_mode_normal` calls it
every frame (`:989`).

## Targets tested (L2)
| # | Address | Bytes | Effect | Script |
|---|---|---|---|---|
| 1 | 0x8033B250 | `xxxx0017 0001xxxx` | Peach cutscene at +23, whole credits, waving at +15739, The End at +16870. Same from Castle Inside (+22) | `pay_targets.py`, `pay_more.py end/inside` |
| 2 | 0x8033B250 | `xxxx0015 0001xxxx` | Straight to The End, +370. Castle Inside +368 | same |
| 3 | 0x8024AEE8 | 240 bytes of **zero** | Zeros are NOPs: `initiate_delayed_warp` slides into `warp_special(-1)`. The End at +362, 12 of 12 start frames. Start and length must be exact | `pay_zero.py one` |
| 4 | 0x8033B178 | `xxxxxxxx 0000131A` | `gMarioStates` action = `ACT_END_WAVING_CUTSCENE`. The End at +1088 | `pay_more.py end act131a` |
| 5 | 0x800FA838 | `05080000 15000238` | Castle Grounds script `CALL_LOOP` becomes `JUMP(script_L2)`. The End at +364. Heap address, Castle Grounds only | `end script_jump` |
| 6 | 0x8033B238 + 0x8033B250 | `0004 0000 0000 0000`, `FFFF 0000 0000 0000` | Play mode 4 with special warp -1. The End at +368 | `end mode4_minus1` |
| 7 | 0x8033B248 + 0x8032DDD0 | `011001F8 xxxxxxxx`, `8032D7CC xxxxxxxx` | `sWarpDest` + `gCurrCreditsEntry`. Peach cutscene at about +20, only if written between `warp_area()` and the end of the same game frame | `warpdest_mid_cred` |
| 8 | 0x8038BE28 | `8007E438 xxxxxxxx` | `sCurrentCmd`, only inside a frame. The End at +364 | `end curcmd_mid` |
| 9 | 0x80000000 | 32 bytes of code, plus any TLB miss | Handler stores target 1 and returns. Peach cutscene starts | `pay_more.py tlb` |

Failed: `sDelayedWarpOp` 0x18 (null credits pointer, hang). `sWarpDest` alone (hang, at frame start and mid-frame). Action 0x1319 (hang).
Action 0x1909 jumbo star (Mario falls under the castle and gets a death warp, both castle areas). Action 0x1918 (scene plays, then sticks at
step 5 because the warp to the castle entrance never happened). `gCurrCreditsEntry` alone (nothing).
Not tested (L0): saved thread contexts, stack return addresses, `sTransitionUpdate`, `gGoddardVblankCallback`, object behaviours. They
need exact pointers and more bytes than target 1.

## The write made by the real RSP (L2, command list edited in RDRAM)
| 24 bytes of audio commands | Result |
|---|---|
| `08000000 FDD00008`, `06000000 0033B250`, `00000017 00010000` (SETBUFF, SAVEBUFF, data inside the list) | 24 of 24 |
| same with 0x15 | 24 of 24 |
| `08000000 00000008`, `04000000 00132C58`, `06000000 0033B250` (copies an existing block) | 24 of 24 |
| `08000000 02000010`, `04000000 00132C50`, `05018000 0033B250` (RESAMPLE saves its state, 0x20 bytes from DMEM 0xF90) | 24 of 24 |
| the copy version while a random pad moves Mario, 48 trials | 32 of 32 when unpaused. 0 of 16 while the pause menu is open: the values stay in place and fire once the game is unpaused (1 of 1, `pay_pause.py`) |

The last list matters: **0x20 bytes from DMEM 0xF90 is the write every derailed run already makes, only with address 0** (H-0001). It needs
address 0x33B250 instead of 0 and suitable first 8 bytes, which are the next four audio samples. The 24 bytes after them may be junk.
In 108 derailed runs (RDRAM read once per VI) those 8 bytes were zero in all but one case (`00020002 00000000`), never a payload (`pay_state8.py`).

## Cache
- `w32()` on a 0x80... address changes only the cache line when it is resident (`host.cpp:92`, ares `dcache.cpp:98`). On 0xA0... it goes to
  RDRAM only (`memory.cpp:205`). All tests above use 0xA0... or the RSP, so they behave like RSP DMA.
- At the start and end of audio tasks, none of the target lines was resident (0 of 960 each, idle and moving; control line 960 of 960). At the end of
  graphics tasks the 0x8033B250 line was resident in 0 of 249 idle and 10 of 249 moving samples (`pay_cache2.py`).
- The 0x8033B250 line never differed from RDRAM, so it is clean: a stale copy can delay the write but does not erase it.
- Mario's action line is sometimes dirty (16 of 979 task ends), so target 4 can be lost.

## Junk around the write (`pay_more.py junk`, 8 fills each)
- After the 8 bytes: up to 0x100 bytes of anything survive (8 of 8). 0x260 hangs.
- Before them: only zeros survive, up to 0x18 bytes. Random or FF bytes there set `sWarpDest.type` and hang. 0x40 bytes before hang even as
  zeros (they reach Mario's struct).
- So a row must start at 0x8033B250, or have zeros from 0x8033B238 on.

## What the known writes hit
- 0x000000 to 0x00001F: only the TLB refill vector. The game never took a TLB miss in our runs, so nothing fetches it: random bytes there,
  at 0x20-0x7F, 0x80 and 0x100 ran 900 VIs, 4 of 4 each. Random bytes at 0x180 (general exception vector) hang within 2 VIs, 4 of 4.
- If something later causes a TLB miss, the CPU runs those 32 bytes from RDRAM (target 9). In almost all derailed runs they are two NOPs and then
  the resampler position word, not useful code. No input is known here that causes a TLB miss.
- 0x0008D0: inside `gZBuffer` (starts 0x80000400). Harmless, 4 of 4.

## Data that already matches (`pay_static.py`, `pay_dyn.py`)
- Static in RDRAM at first control: 160 aligned blocks with op 0x17 and 100 with op 0x15 (any positive timer). Within 60 frames: 112 and 47.
  Timer 1, op 0x17: 0x132C58, 0x174850, 0x174A88, 0x1754C0, 0x391A00. Level vertices, code or leftovers, the same every time.
- Moving play (input only, 4 seeds, 600 samples each): new matches appear in the graphics output buffer (0x227000-0x245FFF) in 574 to 600 samples
  and in the audio heap in 453 to 499.
- In DMEM itself at audio task start or end: 287 to 393 distinct matches per seed in 1200 VIs. They look like quiet audio samples (21 or 23, then a small positive one) or leftovers of the graphics task (L1).
- No existing word in RDRAM is an audio command that addresses 0x33B170 to 0x33B257 (0 found). **The address is the missing part, not the data.**

## Data a player can set
**One controller frame places the target address in the right half of an aligned 8-byte block (input only, nothing forced, `pay_pad.py`).**
Hold L + R + C-left + C-right with stick x -78, y 80: `__osContPifRam` (0x80367050) becomes `FF010401 0033B250`, and
`gControllerPads` (0x8033AFF8) becomes `0033B250 0000...`. Both stay as long as the input is held (60 of 60 VIs).
As an audio command that block does not write by itself: byte 0xFF selects a handler at IMEM 0xF88, which is not microcode
(`pay_imem.py`). It helps only if the RSP reads the word as the second word of another command, or already has it in register $25.

| Where | Values | Use |
|---|---|---|
| `__osContPifRam` 0x80367050 (port 1) | second word = buttons, x, y | the address word, see above. RDRAM writes ignore the low 3 bits, so y 80 to 87 all work (L1) |
| `gControllerPads` 0x8033AFF8 (6 bytes per port) | first word = buttons, x, y | with pads in ports 1 to 4 the array itself can spell SETBUFF, SAVEBUFF 0x33B250, `xxxx 0017 0001 xxxx` (L0, not run) |
| `gMarioStates` 0x8033B170: angles +0x2C, position +0x3C, speed +0x54 | s16 angles, floats | no field pair found that gives the 8-byte value on a fresh file (L1) |
| `gObjectPool` 0x8033D488, `gGfxPools` 0x80207D00 | positions, matrices | large, exact values not studied (L0) |
| `gSaveBuffer` 0x80207700 | save data | almost empty on a fresh file |
| `gDemoInputsBuf` 0x8033B090 | ROM data | not player data |

## Zero writes over code (`pay_zero2.py`)
The derailed writes seen so far carry mostly zeros, so zero-only payloads were searched. Each trial ran 24 VIs from one idle start state (L2).
- `level_update.o` and `level_script.o`, all 291 aligned starts that touch executed code, seven lengths (0x8 to 0x120), 2037 trials, all done:
  2 reach an ending, both from 0x8024AEE8. Length 0xF0 goes to The End. Length 0x120 falls into the credits warp instead; what happens after
  that warp was not followed, and the code stays cleared, so it may repeat.
- Side result: 0x40 bytes of zero at 0x8024AEE8 warp Mario from the grounds into the castle (level 6) without a door. One start state only.
- Length 0x20 (the shape of the usual derailed write) over all other idle-frame code: 8827 of 15915 starts done, lowest addresses first,
  0 endings. About half hang. The rest was not run.

## What counts as finishing
The record's 4:18.983 runs from power-on to the last input (`baseline-1key.md`). Targets 1 and 2 need no input after the write.
Target 1 shows the full ending in game order from the Peach scene on. Target 2 shows only The End. Neither shows the Bowser fight's Grand Star.
Whether a site accepts target 2 as "reaches the ending" is a rules question, so plan for target 1.

## Limits
One emulator, one core, no picture. The RDP is not emulated, so timing with real graphics load and framebuffer contents are not covered.
