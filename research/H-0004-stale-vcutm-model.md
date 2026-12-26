---
id: H-0004
title: Stale model 0x37 in VCUtM
level: L3 for the crash, nothing above L0 for a useful effect
version: us
status: dead
time_saved_estimate: none
---
## Claim
Entering VCUtM from Castle Grounds with C-left pressed on one frame draws an object whose model pointer is left over from
Castle Grounds. The hope was that the player can influence the bytes it leads to and get a function call or a write.

**Result: the crash is real and is triggered by input alone (L3). The bytes are fixed ROM data, so there is nothing to
control. Dead as an exploit.**

## Prior art
- `research/prior-art.md`, section (b): Super Mario Wiki [S] says turning the camera left while the screen is black on entry
  crashes the North American version. That matches what was measured here.
- The same source says it "runs arbitrary code". Here the CPU does not run anything wrong. The graphics RSP reads
  collision data as drawing commands and gets stuck.

## Code path (paths under `external/sm64`)
| Step | Source |
|---|---|
| Four objects placed with model 0x37 | `levels/vcutm/script.c:22-26` |
| VCUtM never loads 0x37 | `levels/vcutm/script.c:49-53`, and the audit below |
| The table is only written by three load commands. Leaving a level frees the pool and does not clear the table | `src/engine/level_script.c:381, 393, 414` and `:313-320` |
| The pointer is copied into the spawn info, then into the object | `level_script.c:457`, `src/engine/graph_node.c:722` |
| The object is active and visible (`GRAPH_RENDER_ACTIVE`, not invisible) | `graph_node.c:727-730` |
| Its behavior is init, `DELAY(1)`, `DEACTIVATE`. It survives one update and is unloaded in the next, so it can be drawn on **one frame only** | `data/behavior_data.c:2134-2140`, `src/engine/behavior_script.c:199, 238-249`, `src/game/object_list_processor.c` `unload_deactivated_objects_in_list` |
| `sharedChild` is walked only if the object is in the current area and in view (depth and horizontal angle, no vertical test) | `src/game/rendering_graph_node.c:747-803, 812, 835-845` |
| The walk writes the object address, then 0, to stale pointer + 0xC | `rendering_graph_node.c:842, 844` |

**What each node type does with bytes nobody checks** (`rendering_graph_node.c:953-1039`): nothing is validated except the
"active" flag bit.
- Call a pointer at +0x14 if it is not NULL: PERSPECTIVE 0x103 (`:239`), SWITCH 0x10C (`:296`), CAMERA 0x114 (`:315`),
  GENERATED_LIST 0x12A (`:489`), BACKGROUND 0x12C (`:510`), HELD_OBJ 0x12E (`:886` and `:904`).
- Queue a display list pointer at +0x14: 0x15, 0x16, 0x17, 0x19, 0x1A, 0x1B, 0x1C.
- Follow a second pointer: OBJECT_PARENT 0x29 (`:864`), HELD_OBJ `objNode` (`:889`), OBJECT 0x18.
- Every type, and the default case, follows `children` at +0x10 (`:943`) and siblings at +8 (`:1038`).

So a controlled node would be a direct function call. That is why the idea was worth testing.

## Disproved if
The stale node, everything it points to, and the display lists it queues are the same bytes for every way to enter VCUtM. **Met.**

## Search budget
3 hours of machine time. Used: roughly 15 minutes.

## Experiments
Engine: headless ares v148 core, US ROM, 2026-12-25. No random seed is involved.

| Command (`scripts/`) | State | Result |
|---|---|---|
| `stale_entry.py`, `stale_tree.py` | forced warp | Slot 0x37 = 0x80195F44 in Castle Grounds and in VCUtM. In VCUtM it lies in **free** main pool memory, 0x39484 bytes above the left end (0x8015CAC0). The whole castle flag tree is still intact |
| `stale_view.py` | forced warp, 14 inputs, held and tapped | Objects exist for one drawn frame. Only C-left (with or without R) brings one into view, the one at x = -1151. C-right, C-up, C-down, stick, A, L, R do not |
| `stale_dl.py`, `stale_hang.py` | forced warp | The RSP hangs on the 40th command, counting the call itself. Same command hash for two movies, two Mario positions and two times |
| `stale_sweep.py paths` | forced warps | Same slot address and the same node header on a first visit, after a VCUtM death exit, after Castle, and after Castle, BoB, Castle |
| `stale_natural.py` | **input only** | C-left on poll 1858 hangs. Polls 1846-1857 and 1859-1865 do not |
| `stale_replay.py` | **input only, power-on, no state** | Replays `runs/stale_vcutm_crash.json`: hang at game frame 1860, same command hash as the forced runs. With that one C-left removed (`--clean`) the game runs on. Log: `runs/stale_replay.log` |
| `stale_audit.py` | source only | VCUtM is the only level that places a model it does not load. Log: `runs/stale_audit.log` |
| `stale_sweep.py` | forced warps, 30 levels, area 1, about 60 frames each | No other object uses a leftover model pointer |

"Forced warp" means: the delayed warp variables were written in RAM, then the game ran its own level change. Difference from a
natural entry: Mario is not at the pipe and the fade-out is not started. The input-only run gave the same pointer, memory
layout and command hash, so the difference does not matter here.

The input-only run is the first 1885 samples of `external/movies/us-1key-2016` plus one C-left.

## What the pointer leads to
1. **The node** (0x80195F44) is CULLING, then SCALE, then six ANIMATED_PART nodes (`levels/castle_grounds/areas/1/11/geo.inc.c`).
   None of these types calls a function pointer, so **no CPU function call can happen**.
2. **The display lists** are segmented pointers, 0x0700C768 first. Segment 7 is now VCUtM's and only 0xACD0 bytes long, so they
   land behind it, in segment 5 (`group8`, the springboard and cap switch data). The first one is physical 0x107458.
3. **The commands**: 36 no-ops, two RDP "set color image" commands (0x14FF50 and 0x00FF9B) with nothing drawn afterwards, then
   `3F3F3F00 3F3F3F00`, the cap switch light color.
4. **The hang**: opcode 0x3F is beyond Fast3D's DMA jump table (`rsp/fast3d.s`, `dispatch_dma`). The entry read is DMEM 0x142,
   which is 0. The RSP jumps to IMEM 0x000, returns to the same `jr` and loops forever (0x000-0x054, 0x3D4, 0x3D8).
5. **No CPU exception**: `__osFaultedThread` is 0 and the CPU sits in the idle thread at 0x80246DD8. There is no bad address.

## Can the player influence it?
| Route | Answer | Level |
|---|---|---|
| Display list heap (matrices and nodes) reaching the stale node | No. The heap holds only 12-byte list nodes, 348 bytes on that frame. Matrices go to the separate `gGfxPools` (`memory.c:535-545`). It would take about 19,500 nodes, and each one needs 16 bytes of a 51,200-byte buffer, so at most 3,200 fit | L3 for the 348 bytes, L1 for the limit |
| Another load overwriting the stale node | Not seen. The node is intact in every entry tested | L2, one natural entry L3 |
| A different previous level | No. The only warp into VCUtM from another level is the pipe in Castle Grounds (`levels/castle_grounds/script.c:30`). The table address does change with the previous level (0x8018E818 from Castle, 0x8018F300 from BoB), but those entries need a RAM write | L1, addresses L2 |
| Changing the commands before the hang | No. They come from ROM data and the first 39 do not depend on game state | L3 for one entry, L2 for the others |
| Making DMEM 0x142 non-zero | No way found. It is reset with the microcode data on each task, and no use of `G_MV_TXTATT` was found in the game source | L1 |

## Other unloaded models
The audit covers level scripts, macro objects, special objects and models named in behavior code. Its "SPAWN?" lines are
over-approximations. I read those code paths: the model is only compared, picked by an object parameter that fits the level, or belongs to
another object type. Limits: Mario's own spawns were checked by reading only, and the runtime sweep saw only the first area of each level for about 60 frames.

## Useful by-products
- **The 2016 US 1 key movie replays in the headless core from power-on to the jumbo star cutscene** (action 0x1909 seen at
  video frame 16201, `runs/stale_m64.log`, script `stale_m64.py`). It gives input-only states in VCUtM, Castle, BitFS, DDD, BitS and
  both Bowser fights. It is slower than the target and is not a new run.
- Fast3D's `G_MOVEWORD` adds an unchecked 16-bit offset and can write any DMEM word, including the overlay table at DMEM 0
  (`rsp/fast3d.s`, `imm_MOVEWORD`, `load_overlay`). If any other bug gives a controlled display list, this may be a way to run RSP code. **L1, not tested.**

## Conclusion
Dead. One frame-exact C-left hangs the game, always in the same way. Nothing on the path is player controlled, and no function pointer is reached.
Not done: a real console, a second emulator, the `skeptic` review (this task could not start subagents).
Reopen only if something is found that writes to 0x80195F44-0x80196037 or to physical 0x107458-0x10758F during VCUtM's load or first frame.
