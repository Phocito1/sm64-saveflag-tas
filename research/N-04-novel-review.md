---
id: N-04
title: Skeptic review of N-01, N-02 and N-03 (new concepts)
level: review. Own tests are L2 where junk was forced, L1 where source was read
version: us
status: done. One concept is worth more time (save flags); nothing is a faster run
---
# N-04 Review of the new concepts

2026-12-25. US ROM only, headless ares v148. My scripts: `verify/novel_*.py`, logs `runs/novel_*`. Polls are controller reads (30/s) with the headset menu in front unless noted.
**No faster run exists. No input-only write to any useful target exists.** Everything below about the save flags uses forced junk (L2).

## Verdicts
| Concept | Verdict | Level that holds |
|---|---|---|
| Junk over the save flags | target **stands** and got stronger; payoff and feasibility **weakened** | L2 |
| Sound and picture steered separately | **weakened**: not independent | L2 (search from save states) |
| `gCurrSaveFileNum` | not checked | L2 as claimed |
| Stage select byte as a junk target | not re-run; the 0x20-byte junk write is a dead end by N-01's own logs | L2 as claimed |
| Sample DMA array overflow | **weakened**: missing check is real, reaching 65 looks impossible | L1 |
| Stale parent pointers, self-eviction, surface pool | not checked | as claimed |
| File index -1 as a CPU store | crash **stands**, known, no control | L4 for the crash |
| TLB miss that runs RDRAM 0 | mechanism **stands**, no route | L2 (crash alone L4) |
| No legal sequence break | **stands**, known | L1 |

## 1. Save flags
What I reproduced:
- **Real derail, then junk, then the door** (`novel_chain.py`). For all 17 triggers in `rsp_vc_survivors.jsonl`: real derail by input, real pictures, then 0x20 random bytes forced at 0x207700 (key 2 bit always
  set). Mario was moved by RAM write from the moat to the front door; the rest was stick input. Junk: 17 of 17 reached the upper floor. No junk: 17 of 17 stayed shut out and the game ran on.
  k 0-8 ran from a save state (`novel_chain.txt`), k 9-16 plus 0 and 3 from plain power-on (`novel_chain_po_*.txt`). So the game is healthy enough after a survived derail. This was not shown before.
- **Junk does not block the ending** (`novel_junkflags2.py`, `novel_junkflags_bits.txt`). Junk at poll 5730 in Bowser in the Sky, then the movie's own input: 8 of 8 fills reach the Grand Star (VI 15985) and
  the credits (VI 17467), the same as the control. Plain build, sound not derailed.
- Junk already in the lobby (poll 5200): 1 of 8 fills (`2076f8:8`) plays on to the credits; one of the other 7 lacks the key bit. The others stop following the movie, most likely because the door scene or stars differ. That is a limit of the
  replay, not proof of harm, and not proof of harmlessness either.

What is wrong or inflated:
- **The 97.8 s saving assumes an impossible order.** N-03 writes at poll 2120 and uses Exit Course at 2136, before any trigger. The real trigger is in the air at parallel universe distance (action 010208b0 in all 17),
  where Exit Course is not offered (`ingame_menu.c:2998`). Mario leaves by the warp floor and lands in the moat (`levels/vcutm/script.c`, node F3 to Castle Grounds node 07).
  My chain gets to the lobby at poll 2540 at best, *with* Mario moved to the door, against 5165 in the movie: **under about 88 s, minus the swim from the moat, which nobody has measured**.
- "Any junk is harmless" was tested for 260 VIs and one door. See above for what holds now.
- Bit 9 (`SAVE_FLAG_MOAT_DRAINED`) is set by half of all junk and changes the moat Mario lands in. Both cases need a route.
- The part from the lobby to Bowser 3 with 0 or random stars is still unplayed.

Rate (`novel_recount.py`, `novel_recount.txt`):
- 3103 real derails are only **1467 distinct outcomes** (list end plus writes). 0 hits confirmed.
- The offline density counts 1680 writes, but they are 468 distinct addresses from 34 pictures and 22 sound states. They are not independent, so the error bar is wide. The mean agrees with the
  real game: 3 real 0x20-byte writes in bank 0x20 (two identical) out of 3103 give about 2^-21 for the four starts.
- With repeats removed, blind search costs roughly 1000 hours per key hit and about ten times that for a surviving one. N-01's 500 to 1500 hours is the right size only at its upper end.

## 2. Sound and picture
- `novel_axes.py` (seed 77, 8 movement plans, 10 values of the poll from which R is held; `novel_axes.txt`, lines before the first SUMMARY without a derail are from a first version without the B kick and
  should be ignored): 80 of 80 derail (plans with fewer than two derails were skipped, so this is not a derail rate), and **every camera value gives a new picture** (10 of 10 in each plan).
- But the camera also moves the sound: 3 to 7 different list ends per plan, usually within about 0x50 bytes, and 6 to 10 different write sets out of 10. So "choose a picture, then the sound" is only half true:
  buttons keep the picture (N-01, 1113 of 1113), the camera does not keep the sound.
- Reaching the list end is not enough. On picture 41a3d479 the farm hit the wanted end 0x1D2058 **5 times on the right picture** and wrote to the target 0 times. The full sound state must match.
- **Save states change the outcome.** k 9-16 freeze when started from a state at poll 2240 and survive 8 of 8 from power-on, with different DMA counts. `rsp-natural-pictures.md` saw the same (9 of 22). Every hit
  from a state-based search can vanish at power-on, so its yield must be discounted.

## 3. TLB miss and file index -1
- `novel_erase.py`: fault at poll 526, cause 3 (TLB store miss), bad address 0x14, PC 0x80175044, in the plain and the picture build. Without the last press the menu lives on. Known glitch (Super Mario Wiki,
  TCRF, Kaylee and Tyler Kehne on TASVideos).
- `seq_tlb.py` rerun: a forced handler at RDRAM 0 runs, the control crashes. Instruction cache behaviour on a console was not tested.
- As a route it is L0: the file select comes back only after Game Over or Save & Quit, and no 32 useful bytes exist.

## 4. Sample DMA array
`load.c:306` has no bounds check, confirmed. But `gMaxSimultaneousNotes` is 16 (read from RAM), one DMA covers 0x510 bytes or 2304 samples, and a note uses at most about 2176 samples per audio frame at the
pitch limit. That is one or two requests per note, about 32 in all, plus restarts. Reaching 65 is not plausible. L1, not proved.

## 5. Legal order
`novel_graph.py` uses a separate, looser parser of all 302 warp lines. With nodes 03/04 blocked, castle area 2, BitS and Bowser 3 are unreachable; unblocked (control) they are reachable. Agrees with N-03. Known to players.

## 6. CPU corruption (N-02)
Not re-run. By its own numbers only 5 of 694 input-only trials got to parallel universe distance, so "nothing found" says little about extreme positions. The stale-pointer tag has no positive control.

## Prior art
Four web searches: nothing on writing junk to the save flags in RAM as a route, on a 32-byte handler at RDRAM 0, or on camera and sound as separate controls. Search extracts only, Discord not searchable. Not proof of novelty.

## Best lead and the deciding experiment
**Lead: junk over the save flags, reached by pairing many pictures with many sound states offline.** The target needs no exact data; only the address is hard, and the offline model tests about 10,000 pairs per second
per process (1.35 million evaluations in 113 s, `farm.101.log`) against about 0.4 real derails.

Experiment, about 2 hours:
1. Fix one movement plan. Record 50 cameras (R poll, C buttons before the jumps) and 50 late button patterns, all from **power-on**, with picture and full sound state (audio RDRAM, DMEM) at the first derail.
2. Predict 100 unseen camera and button pairs offline from picture i and sound j. Run those 100 for real.
3. **Go** if at least half have the predicted first write. Then 1000 cameras x 1000 sounds per plan is worth a search, at about 2^-21 per pair. **Stop** if under 10 %: the pairs are not real, and the save flags cost
   1000 hours or more by blind search.
Before any long search also play the route once by input with forced flags: moat to lobby, upstairs, BitS, Bowser 3. If it does not beat the baseline by a wide margin, drop the lead.

## What all tracks missed
1. The order problem: no Exit Course after the trigger, so the payoff was overstated.
2. Nobody timed or played the route after the write (moat, moat drained or not, lobby to BitS with odd star counts).
3. Survival after a real derail had not been tested through level changes. Now it has, 17 of 17.
4. Hits from save states do not carry over to power-on reliably.
5. Survivors make 4 to 181 oversized DMAs, some in later derailed tasks (`novel_chain*.txt`). Several tries per run were priced only in N-05, not for this target from power-on.
6. No console evidence for any of it: reserved RSP opcodes, DMA timing and survival are ares behaviour.

