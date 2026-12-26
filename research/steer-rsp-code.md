# RSP code or command lists from memory the player shapes (strategy 3)

US ROM (SHA-1 9bef1128717f958171a4afac3ed78ee2bb4e86ce). 2026-12-25. Belongs to H-0001 and H-0003. No skeptic check yet.
Engine: headless ares v148 with real pictures ("vk"), one emulator family. Offline: `scripts/imm/brute.cpp`, an RSP interpreter derived from
`scripts/smp`, in which reserved opcodes do nothing, as in ares (`rsp/decoder.cpp`). No run is timed here.

## Answer
**Dead as a way to start the ending.** Neither route beats putting the address into the picture directly (about 41 bits,
[rsp-natural-pictures.md](rsp-natural-pictures.md)).
- **RSP code from the depth buffer: dead.** The loads that really happen fetch constant bytes, or depth values that decode to no-ops. All 352 forced cases
  loop for ever and write nothing.
- **Command list from player memory: the mechanism works (L2), but the odds are worse than 41 bits.** With poked pixels the controller word becomes
  the exact RSP write address. The pointer to the controller data costs as many bits as the target address itself.

## 1. Survival case confirmed (L3, one emulator)
`scripts/imm_survive.py`, power-on, input only, no memory writes, no state loads, no hooks. Log `runs/imm_survive.log`.
| Trigger | List-end reads (count 255) | Result |
|---|---|---|
| Entry 11 of `runs/mov_vc_trigger_list.json`, headset, 2 runs | 2 | alive for all 600 video frames watched, Mario leaves VCUtM |
| Same tail, stereo | 0 | alive |
| Other 20 entries and the moat movie | 1 or more | game timer stops 2 to 10 video frames after the start of the watch |

In all 21 dead cases the audio task is still the active one. Entry 8 also has a faulted CPU thread. In several the RSP was in bytes that are not microcode.

## 2. What decides the load address
Handler value v = the halfword at DMEM 0x10 + 2 x opcode. The target is v & 0xFFC. Code below 0x080 is still `rspboot` (`rsp/rspboot.s:13-19`).
| v & 0xFFC | Microcode source | Level |
|---|---|---|
| 0x010-0x038 | v itself, sign extended, low 3 bits dropped. v = 0x0010-0x703B gives 0x000010-0x007038, v >= 0x8000 is out of range | L1, L2 |
| 0x00C | the word that contains v, so 0x0Cxxxx-0x0Fxxxx | L1 |
| 0x008 | word at DMEM 0xFD0 (row + 0xC50): any address | L1 |
| 0x070, 0x078, 0x080-0x088 | no load. List pointer from DMEM 0x30 + 2 x opcode, size from 0x34 + 2 x opcode | L1, L2 |
| 0x08C | only the size is reloaded | L1 |

**How often, natural triggers with real pictures** (all audio tasks after 22 input-only triggers, `scripts/imm_tasks.py`, `imm_origin.py`; the offline
interpreter gave the same DMAs as ares up to the wild jump):
| Kind of derailed task | Tasks | IMEM load | Normal end |
|---|---|---|---|
| Picture command (list-end read) | 29 | 0 | 28 |
| Sample driven (LOADBUFF with the previous pan shift fills DMEM from the audio heap) | 31 | 5 | 5 |

- The 5 loads: 0x18 (entries 4, 5, 16), 0x20 (entry 7), 0x3018 (entry 18). (L3 for the loads, input only)
- Quiet samples are small numbers, so they often give handler values near 0. Pictures do not: 0x010-0x038 is 1 pixel in 61,000.

## 3. Depth buffer as code
- **0x0000-0x17FF never changes.** It is byte-identical in 32 dumps from VCUtM and the moat. Depth lines 0 to 7 hold leftover object names ("spot", "U2"...), not
  depth. So loads from 0x10-0x38 contain nothing the player shapes.
- **Lines 8 and up are real depth.** VCUtM: 0x5B14-0x6678, moat: 0x5944-0x8EB4 on the lines sampled. As opcodes these are reserved (no-op) or byte loads. For the
  VCUtM pictures tested, sources 0x2010-0x7038 decode to 100% reserved.
- **Cleared depth** 0xFFFC is opcode 0x3F, also a no-op. (L1)
- **Forced test, L2, offline:** pixels 0x0010-0x703B in steps of 4 on 4 natural derails, 352 cases: no BREAK, no RDRAM write, always an endless loop
  (`scripts/imm_const.py`, `runs/imm_const.txt`).
- **A useful program is out of reach (L1).** `mtc0 rt, SP_WR_LEN` needs a pixel of depth 0x4080-0x409F followed by one of 0x1800-0x1FFF (or 0x9800-0x9FFF), so an
  edge between two depths inside one pixel pair. At least 4 such exact pairs are needed in a row, about 20 bits each, plus address and data.

## 4. Every address tried (offline, handler and address forced, rest natural)
"Useful" = the run ends with BREAK and leaves a credits value at 0x8033B250, exactly the right zeros at 0x8024AEE8, or the waving action.
| Sweep | States | Addresses each | Useful |
|---|---|---|---|
| Microcode from any address (handler 0x008) | 4 | 524,288 | 0 |
| List pointer to any address, positive size | 3 | 524,288 | 0 |
| List pointer to any address, negative size | 8 | 524,288 | 0 |

- One microcode address (0x321F88, one state) left a credits value, but in an endless loop with 165-row writes, so the audio task never ends.
- Positive size: 98.7% to 99.9% never end, because natural sizes are huge. Negative size: one command runs, then a stop, in about 60%.
- 13 of 4.2 million negative-size pointers changed the 0x8033B250 block and ended, none with the right value.
- Two of them zeroed the 0x8024AEE8 block, but as part of 177 and 219 KB of stripes. Those bytes put into the live game crash it at once (L2, `runs/imm_apply.log`).
- Limits: 20,000 to 60,000 instructions per run; some vector instructions are skipped; memory contents are those of the captured frames.

## 5. Lists named by the picture
Rows for every possible list end on 18 different natural pictures (34,380 rows, `runs/imm_reload.txt`; not every list end is reachable):
| Event | Share |
|---|---|
| First command reloads the list pointer | 314 rows, 2^-6.8 |
| Pointer below 4 MB | 53 of 314: main pool 35, 0x25C00-0x5C000 18. None in controller data, object pool, graphics pools or save buffer |
| Size negative, so the task can end | 8 of 314. No size between 1 and 0x20000 |
| A SAVEBUFF handler somewhere in the 128 table entries (59,210 rows, repeated pictures included) | 68% |
| Loader pixel for any address (0x008) | 0 of 2.4 million pixels |

**Forced test with the controller as the list (L2: 9 or 10 poked pixels, state load).** `scripts/imm_padmix.py`, second list-end read of entry 11. Pixels name pointer
0x367050 (`__osContPifRam`), size 8, a SAVEBUFF handler for opcode 0x7F, and the data.
| Controller word | How | RSP write | Result |
|---|---|---|---|
| 0010B250, 0030B250, 00100050, 0010B200 | real input | exactly that address, 16 bytes | game runs on |
| 0033B250 | real input | none | the C buttons remove the second list-end read |
| 0033B250 | **word forced in RAM** | 0x33B250 | credits entry set in the same video frame, game runs on |
| 0033B250, natural pixels | word forced in RAM | 0x1962D0 | no ending |

- The buffer holds the poll before the current one. At the first list-end read of entry 11 that is the kick (B) the trigger needs, so it is not free there.
- Not tried: holding both C buttons from much earlier.
- **Four controllers (L1).** `gControllerPads` cannot spell the whole payload alone, against the L0 note in payload-analysis. The upper half of the first command's second word is the
  error byte and padding, so SETBUFF cannot set the output buffer. DMEMMOVE could move the data to DMEM 0x5C0, but the output buffer must still come from the picture.

## 6. Feasibility in bits
| Route | Bits that must match |
|---|---|
| Direct picture write (other study) | about 41 |
| Picture names the controller buffer | about 66: reload handler 6.8, pointer 21, size 9, SAVEBUFF at opcode 0x7F 5.6, count 8, data 16 |
| Picture names any list, natural memory | about 46: reload 6.8, negative size 5.3, block hit and clean end 18.3, data 16 |
| Microcode from any address | handler below 2^-21 per pixel, then below 2^-21 per address |

- These treat pixels as independent, so they are rough.
- Exact control: 0 bits of pixels. Input chooses among pictures; it does not set pixel values. With the controller route it also sets the address word, up to 22 useful bits, but
  naming the buffer costs 21.
- Attempts: at most about 86,000 an hour (2^16.4) with 4 workers. This is a speed limit (240 video frames a second, 40 per attempt), not a measured yield of distinct triggers.
- 2^46 / 2^16.4 is about 2^30 hours. **Hopeless by chance, so no input search was run.**

## 7. Why one specific star?
No source gives the reason, and it is not settled here.
- **In Castle Grounds the course does not matter (L2, `scripts/imm_star.py`).** Flags for CCM star 3, CCM star 1, BoB star 1 and JRB star 1 changed the same number of words per
  region and the same framebuffer lines, 15 to 30 (the HUD digit). The row the RSP reads is on lines 161 to 185. Only the save byte differs (0x20770F = 4 for the penguin star).
- **Inside CCM it does matter (L1).** With star 3 and no other, the act menu offers acts 1 to 3 (`src/menu/star_select.c:103-135`); with no star only act 1. The racing penguin exists only from
  act 2 on (`levels/ccm/script.c:43`). With other CCM stars the offered acts and star colours change.
- **Guess (L0):** the proof of concept ran inside CCM and needed a certain act, so certain objects, sounds and picture. If so, it says nothing about a clean file in VCUtM.

## 8. What failed or is open
- First version of the controller test aimed at the first list-end read and wrote to 0x1D3188: the buffer held the kick poll `40100000`. Log `runs/imm_padlist.log`.
- Not checked: a second emulator or console; the graphics RSP; RDP commands started by the derailed RSP (seen in under 1% of the code sweeps).
- 0x08C (new size, old pointer) continues into whatever lies behind the list. Read from source only.

## 9. Next experiment
Leave this route. Its one reusable result is that **the last poll before the read is exact, player-chosen data in RDRAM**. Test whether a sample-driven task (section 2) of entry 11
ever takes a list pointer or a second command word from there: run the offline interpreter on its four derailed tasks for many input tails and log every pointer it loads.
Stop if no pointer within 0x367050-0x36708F or 0x33AFF8-0x33B00F appears in 10,000 tails.
