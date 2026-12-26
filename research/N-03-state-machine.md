# N-03: sequence breaks in the game's own state machine (no memory corruption)

2026-12-25. ROM: US only (SHA-1 9bef1128717f958171a4afac3ed78ee2bb4e86ce). Engine: headless ares v148, unmodified ROM, empty EEPROM.
Polls = controller reads, one per game frame (30/s). VI = video frames (about 60/s). `file.c:line` is under `external/sm64/src/`.
No skeptic check yet. Budget: 6 hours of machine time, 4 processes. Used: see the end.

## Claim tested
Some legal order of inputs makes the game start a level, the credits, a grand star, the stage select or the ending from a place that the published
routes never use.
**Disproved if** (a) a warp graph that is too generous still cannot reach Bowser in the Sky without key 2, and (b) an overlap fuzz of the baseline
finds no warp edge outside that graph.

## Answer
**Dead for a legal route** (within the budget below). Both conditions hold. Level order is fixed by one bit test, not by geometry.
Two useful by-products, both only of value together with memory corruption:
1. **Save flags as a target (L2).** One bit in RAM opens the upstairs door from a fresh file. Three junk writes out of four are good enough.
2. **An input-only TLB miss (crash known, cause measured here, L4).** The CPU then runs the 32 bytes at RDRAM 0, the same 32 bytes that every
   derailed audio run overwrites. No useful payload is known.

## 1. Warp graph (L1) `scripts/seq_graph.py`, `scripts/seq_closure.py`, `runs/seq/closure.txt`
`sWarpDest` is written in one place, `initiate_warp` (`game/level_update.c:615`), from a warp node or painting node of the current area, the constant pause exit
(6/1/0x1F, `:1022`), or the credits table (`:853`, `:868`). A missing node gives NULL, not a neighbour's node (`game/area.c:149`).
The closure lets Mario use **every** node of an area from anywhere (so any parallel-universe or clip position is included), swap areas of a level freely
and ignore star doors. Only the key test (`game/interaction.c:905-943`) is kept.

| Allowed | Places | Castle upstairs, BitS, Bowser 3 |
|---|---|---|
| no key | 28 | not reachable |
| key 1 only | 28 | not reachable |
| key 2 | 45 | reachable |

- Castle area 2 is entered from outside only through lobby nodes 03/04 (the key 2 door) or from levels that are themselves entered from area 2.
- Key 2 is given only in level 33 (`game/save_file.c:394`), 33 only from BitFS, BitFS only from the basement.
- Why each stop of 18,16,6,19,33,6,23,6,21,34 is there: 18 (VCUtM) and 16 lead through the moat door into the basement without key 1; 19 and 33 give key 2;
  23 (DDD) is entered only to use Exit Course, which drops Mario in the lobby. DDD is the only stop that the graph does not need: the basement has its own
  doors to the lobby. That is a movement question, not a sequence break.
- Prior art: players already say the upstairs door cannot be skipped because its area loads only through the door
  (https://ukikipedia.net/wiki/Key, https://www.speedrun.com/sv-SE/sm64/forums/nn5ii, https://tasvideos.org/Forum/Posts/458599; read as search extracts).
  So the result is **known**; the graph proof only makes it exact.

Questions that the source answers (L1):
- Painting floor against area: the floor list and `paintingWarpNodes` are loaded together by `load_area`, and castle rooms are not areas. No mismatch found.
- A delayed warp that survives an instant warp (`change_area` does not clear `sDelayedWarpOp`): possible in castle area 2, DDD, SSL, TTM and WDW, but every
  destination in those areas stays in the same level or is one of its own exits.
- Two warps at once: `play_mode_normal` (`:962`) tests painting, then delayed warp, then `sTransitionTimer` before pause, so one request wins whole.
- Objects: the grand star depends on Bowser's behaviour parameter (`game/behaviors/bowser.inc.c:1164`), which comes from the level script. A star or key
  gives progress by current level and course. Nothing carried from another level can change it.

## 2. Title, demos, file select
- **Demos (L3, input only: no buttons).** All seven demos ran (levels 30,24,5,4,12,7,27, then 30 again). Save data did not change, `gCurrDemoInput` went back to 0
  each time, and leftovers of a warp are cleared by the next level init. The first demo starts at VI 2882, later than the whole intro.
  `scripts/seq_demo.py`, `runs/seq/demo.txt`. Dead.
- **File select fuzz (L3).** See the table in section 3.
- **"Erase file -1" (known crash).** Copy, empty file, Check Score, empty file, Erase, Yes. Known from the Super Mario Wiki, TCRF, and a TASVideos post by Kaylee that credits
  Tyler Kehne (https://tasvideos.org/Forum/Posts/407706). The wiki calls it an address error, Ukikipedia a write to NULL.
  Measured here: **TLB miss on a store**, bad address 0x00000014, PC 0x80175044 in `print_erase_menu_prompt`, at poll 526. Input only, power-on, repeated blind.
  Control (same input, no last click) lives on. `scripts/seq_erase.py`, `scripts/seq_menu.py replay`, `runs/seq/erase.json`, `runs/seq/erase_replay.txt`. L4 for the crash.
  Cause (L1): `sMainMenuButtons[-1]` is a zero word at 0x801B99F4 (`menu/file_select.c`, last lines of the YES branch).
- Copying from file -1 is not reachable: `COPY_PHASE_COPY_WHERE` needs a chosen file first (`menu/file_select.c:783`). (L1)

## 3. Overlap fuzz (L3 inputs, save states only restart a window)
`scripts/seq_explore.py`, summary `scripts/seq_sum.py`, logs `runs/seq/ex1_*.jsonl`. From polls of the US 1 Key movie, around every load, text box, pause, menu, door and pipe:
one START at every offset, START + down + A at every offset, one other button, random mashing, letting go, dropped or repeated polls. Seed 1.
Flagged: warp edges not in the level scripts, unknown state keys, save flags other than 0x01/0x20/0x80, credits or debug byte set, special warps, faults.

| Run | Trials | Result |
|---|---|---|
| Controls (unchanged input, one per window) | 45 | nothing new, 45 of 45 |
| Changed input, 45 windows from poll 1600 to 7590 | 6435 | **0** warp edges outside the scripts, 0 new save flags, 0 special warps other than the game's own reset, 0 early credits (not tested in the last two windows, 7560 and 7590) |
| of these: new state keys | 42 | summary lines all read, the oddest one replayed (p4790 i87): pause or save menu cells in other places, a normal death, and paintings to levels 11 and 14. Legal edges |
| of these: floating point fault in `mtxf_to_mtx` | 274 | the camera draws Mario at PU distance (polls 2215-2425 and 3545-3560). Same family as the known PU crash. Not a TLB miss |
| of these: floating point fault in `push_or_sidle_wall` | 2 | same cause, wall push at high speed near poll 2405-2425. Not a TLB miss |
| of these: hang without a CPU fault | 5 | all 5 have C-left on poll 1858: the known VCUtM stale model freeze (H-0004, Super Mario Wiki) |
| File select walks, 150 random menu walks, seed 1 (`runs/seq/menu1.jsonl`) | 149 + control | 1 crash: "erase file -1" again, this time without opening Copy (PC 0x8017501C). File number always 1-4, no save flags |

The file select crash changes score ages and the signature of file D's backup before it dies (`save_file.c:271`, seen at 0x802078BC-0x802078FF). Kaylee's post says the same about file D.

Limits: the windows follow one movie, 143 changed inputs each, 110 polls long. Rare frame-exact overlaps with exact positions can be missed. The source argument of
section 1 does not have that gap, the fuzz is its check.

## 4. Target: the save flags (L2, forced bytes) `scripts/seq_savebyte.py`, `runs/seq/save_*.txt`
The door reads `gSaveBuffer.files[0][0].flags` (0x80207708), bit 5 or bit 7 = byte 0x8020770B & 0xA0. The checksum is only read at power-on.
Forced write while Mario is in VCUtM (poll 2120), then Exit Course and a walk by stick only:

| Bytes written | Upstairs door |
|---|---|
| none (control) | text "needs a key", stays shut |
| flags 0x00000021 | opens, second floor |
| 56 random bytes over file A, seeds 1, 2, 3 | opens, second floor |
| 56 random bytes, seed 4 (both bits happen to be 0) | stays shut, as predicted |

- Chance that random bytes are good: 0.75. If they also cover the star bytes 0x8020770C to 0x80207724, 0.747 for key **and** 70 or more stars (100,000 draws).
  70 stars also switch off the endless stairs (`game/level_update.c:535`) and open the star doors (`game/interaction.c:1001`): no BLJ needed there (L1, not played).
- Worth: Exit Course puts Mario in the lobby at poll 2173. The movie gets there with key 2 at poll 5107. Difference 2934 polls, about **97.8 s**
  (30 polls/s), minus the cost of the write. BitS and Bowser 3 remain. No run to the end was made with the forced bytes: replaying the movie's own upstairs input
  from the lobby lost sync at once, because the camera and position differ.
- Tolerance: about 0.4 bits of data instead of about 41 for the 8-byte ending payload. The address is the whole problem.
- **Obstacle:** no input-only write lands there. Natural derails wrote 0x000000 and 0x006B18 (H-0001) and rows from 0x0041C8 to 0x2029CF (`steer-big-writes.md`).
  By that file's row spacing, a start of 0x91C8, 0xB1C8, 0xD1C8 or 0xF1C8 would cover the save buffer (arithmetic only), but those handlers never end and the game freezes.
- Prior art: nothing found on corrupting the save flags in RAM as a route (two web searches). The value of the bits themselves is common knowledge.

## 5. Input-only TLB miss plus the write at RDRAM 0 (parts L2 to L4, chain L0)
`payload-analysis.md` target 9 needs "any TLB miss" and knew no input for it. Section 2 gives one.
- `scripts/seq_tlb.py` (forced, L2): 32 bytes of handler code put at RDRAM 0 before the last click are **executed**; the menu lives on. Control crashes. `runs/seq/tlb_*.txt`.
- The derailed audio run writes 0x20 bytes at RDRAM 0 by input alone (H-0001, L3).
- Obstacles: (1) the file select comes back only after Game Over or Save & Quit, and the derail must survive until then (17 of 195 VCUtM derails survived the length tested);
  (2) the 32 bytes are audio resampler state, so far zeros plus a position word; (3) a single jump to a game function returns to the bad store with EXL still set and then
  faults for real (L1), so more than one good word is needed. No payload was found.

## 6. Failed or dead
- Demo leftovers, intro skip by demo. First demo is too late and leaves nothing.
- START during the save menu after the key (stale "exit course" choice): one frame gap closes the menu state first (L1), no hit in the fuzz windows run there.
- NULL warp node by a wrong op: node F1 exists in every playable area, F3 falls back to it, F0 is missing only where no exit star exists. (L1)
- PU walk to another level's trigger: covered by the closure, no new edge exists.

## Search spent
About 3.3 process hours: explorer 3 x 53 minutes (4 processes at most), menu walks 8 minutes, the rest single replays. Budget not used up; stopped because both disproof conditions hold.
