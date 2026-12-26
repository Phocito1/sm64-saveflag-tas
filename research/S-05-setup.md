---
id: S-05
title: A shorter setup before the save-flag glitch
level: L4 for the derail with the shorter setup (full input file from power-on, unmodified US ROM, one emulator build). No key hit with it yet
version: us
status: open
time_saved_estimate: 35 video frames (0.58 s) at the derail against hit 2; Castle Grounds after it about 40 to 50 video frames earlier than with the old head
---
# S-05 A shorter setup before the glitch

2026-12-25. US ROM only. VI = video frames from power-on (60 per second). Poll = controller read (30 per second).
**This is not a run and not a faster run.** It is a faster beginning for the hit search. No skeptic check yet.

## Claim
The derail in VCUtM can be reached from power-on earlier than VI 5011 (hit 2), by input only, with derails at a normal rate.
**Disproved if** the shorter input does not derail in at least half of 20 random plans played from power-on in fresh processes.
**Budget** 2 hours, at most 8 emulator hours, at most 5 emulators. This file was written after the tests; the limit of 20 plans was set before. For about two minutes twice, 6 of my emulators ran at once.

## Answer
| Part | Saved | Level |
|---|---|---|
| Headset menu: 4 presses, best cursor path | 12 VI at Castle Grounds (792 against 804), 13 VI at the derail | L4 |
| No jump kick before leg 1 | about 18 VI at the derail (4982 or 4987, was 4998 to 5010) | L4 |
| Long jump chain ends 5 polls earlier | 6 to 13 VI at the derail | L4 |
| **All three** | **derail at VI 4976. Hit 2: 5011, so 35 VI. Random plans with the old head: 5011 to 5023** | L4 |
| Exit from VCUtM after a survived derail | Castle Grounds at VI 5134 to 5138 (6 runs). Old head: 5175 to 5188 (5 runs) | L4 |

"L4" here means: the derail happens with the full input file from power-on, one emulator build. The save flags were not hit.
The best head is `runs/su/prefix_best.json`.

### Derail and survival rate
Random plans, aimed with a save state (tooling), each played as a full input list from power-on in a fresh process, vk build, 5000 VI watched after the derail.
"Survived" = the game still moves 5000 VI after the derail. Survivors that left the level stood still for 31 VI at most (the level change), unless noted. All others stood still for 4840 to 5000 VI, so to the end.

| Head | Pan class | Runs | Derails | Survived | First long DMA at VI | Castle Grounds after it |
|---|---|---|---|---|---|---|
| Old head (control) | old pool, mixed | 23 | 22 | 5 | 5011 to 5023 | 5175 to 5188 |
| New menu only, same 23 plans | old pool, mixed | 23 | 22 | 8 (one after 413 VI still) | 4998 to 5010 | 5162 to 5171 (5583) |
| + no jump kick | -3 and others | 24 | 21 | 4, only 1 left the level | 4982 or 4987 | 5156 |
| + earlier chain, several heads | -3 | 12 | 12 | 1 | 4974 | 5132 |
| + earlier chain, `prefix_class3.json` | -3 | 24 | 24 | 2 | 4974 | 5135 (5195 after 65 VI still) |
| + earlier chain, several heads | -2 | 28 | 25 | 7 | 4976 | 5134 to 5137 |
| **+ earlier chain, `prefix_best.json`** | -2 | **21** | **21** | **6** | **4976** | **5134 to 5138** |

Pan class -3 is 2 VI earlier but survives less often (3 of 36 against 13 of 46 for class -2). So the class -2 head is the one to use.
No run changed the save block. In 155 random plays that is expected; it says nothing about the hit rate.

## 1. Headset menu
- `scripts/su_menu.py` (save state at file select, L2), result `runs/su/menu_fast.json`, then played from power-on.
- Presses: Start, Sound, Headset, File A. Nothing else is clicked.
- First cursor movement at poll 136, Sound at 147, Headset at 164, File A at 189, Castle Grounds loads at poll 224. The old menu: 230. The published movie without a menu: 171.
- Why this is about the floor: the cursor moves at most 15 units to the right per frame and needs 12 frames to the Sound button. The waits after each click (17 and 25 polls) were searched completely.
- The movie part after it still syncs (same positions and speeds at all polls compared, `runs/su/tr_head.txt`). Movie poll = poll - 53 with this head, it was - 59.

## 2. Earlier derail
**No jump kick.** The movie does a jump kick after the last long jump, so that Mario is lifted to the rising elevator. That takes 4 frames (movie polls p + 7 to p + 10, p = last long jump).
We do not need it. Mario already walks at p + 6, and the elevator image is found when it is at most 78 units above him. It rises 10 a frame, so leg 1 works at p + 6 and p + 7.
The movie has to wait for the turn of the elevator at movie poll 2249. The glitch does not. (`scripts/su_short.py`, `scripts/su_gen3.py`)

**Earlier chain.** In the movie Mario lands on the elevator at poll 2183 and starts the first long jump at poll 2207. He may start at 2201: one slow step, brake, idle, three walking frames, crouch, long jump with the stick back.
He lands on the rising elevator at poll 2223 with speed about -14 (movie: 2227 and -14.5). The movie has speed -674,815 at poll 2281, this head has -687,569 at poll 2276. (`scripts/su_chain2.py`, 4 seeds, 124 full chains in 618 tries that landed)

**The pause menu has to stay** (6 polls from 2187 on). It sets the R camera to Fixed. A first version without it was 6 polls faster, but the camera then followed Mario, and the one plan tried on it stopped the game after leg 1.

**Floor of this method** (offline search, 57 heads, 1.97 million speed plans, `runs/su/multi*.log`):
- The first bad pan is at poll 2291 at the earliest, two polls before the plans of the chosen head (2293). The 5 tries for 2291, all on one head, failed (he was pushed off the elevator before leg 1), so 2291 is not shown to work.
- Less speed needs more turning frames between the two legs, more speed needs more long jumps. This is a search result, not a proof of the floor.
- The chain cannot start much earlier: each long jump has to land at once, which needs the elevator to rise at least 7.5 units a frame (30 units of jump speed in 4 steps, L1). At poll 2206 it rises only 7.

**What changed for the hit search.** The old head derails at an odd VI and the first long DMA ends its list at 0x1d1f.. to 0x1d23... The new heads derail at an even VI (4976, 4974) and the list ends at 0x1d53.. to 0x1d54.. (0x1d51.. for class -3). The new menu alone already does this (VI 4998 to 5010, list end 0x1d51..).
This is the other of the two audio list buffers. I do not know if key hits are as common there.

## 3. Faster exit after the write
Nothing better was found. After the derail he falls from about y -930 to -4505 (57 frames), then 20 frames of warp delay: 158 to 165 VI from derail to Castle Grounds, with any head (one run 174, two runs more because of a longer stand-still).
Checked and dropped:
- **The movie's exit** (elevator turns under him and throws him down at once, 60 polls faster). It needs his last elevator frame to be the one before the turn, and the far pan needs a second leg to the left.
  Two far steps in two consecutive frames, both onto elevator images: no solution for any speed from 4.4 to 12.6 million (`scripts/su_two.cpp`, 169 million speed plans; `scripts/su_lat.cpp`, empty list).
- **One universe east at the turn** (he would end 515 units above the exit height). Leg 1 with one quarter step crashes the game in `push_or_sidle_wall` (`mario_actions_moving.c:670-677`), 3 of 3 plans. Dead.
- **Floorless strip next to the elevator image** (starts the death warp). Mario then cannot act, so there is no second leg. Read in the code only (L1).
- **Ground pound instead of falling:** slower by arithmetic, his spin costs about 10 frames (L1).
- **Dive before a single leg** (slows the camera focus to 0.07, `camera.c:555-558`): gives at most about 14,000 units to the side, 80,000 are needed (L1).

## 4. Castle Grounds alone
Not reopened.

## Failures
- 3 of the 4 plans that survived with the short setup on the movie's own chain stayed in VCUtM for the 5000 VI watched. The cause was not looked for. The survivors with the best head left the level.
- Many heads do not work at all: he is pushed to x 1457 and stops before leg 1. The reason is not known, the planner does not see it. The chosen head missed 0 of 21, the class -3 head 1 of 25.
- Head chainp24_8 made input lists, but 0 of 3 derailed.

## How to use the head
- `import su_patch2` before anything from `fast_lib`, `pair_gen`, `pair_farm`. It puts `runs/su/prefix_best.json` in front (HEAD 2239, movie poll = poll - 53).
- `su_world.World2` instead of `fast_lib.World`. Tested: 12 of 12 plans derailed (states, L2). Kick is always 0. R may be held from base + 12, C buttons are free before that.
- Old plan pools do not fit. Use `runs/su/clean2_class2.jsonl` (385 plans, class -2) or `runs/su/clean2.jsonl` (1155), or make more with `su_multi.py` and `su_filter.py`.
- `scripts/fast_farm.py` (SPLIT 2207, camera polls from 2192) and `scripts/pair_run.py` (HEAD 2249) have old numbers in the code. Work on a copy. For checks from power-on use `scripts/su_rate.py run`.

## Experiments
| Date | Engine and version | Command | Seed | Result |
|---|---|---|---|---|
| 2026-12-25 | headless ares v148, plain | `su_menu.py`, `su_trace.py runs/su/head_movie.json` | none | Castle Grounds VI 820, was 833. Movie syncs |
| 2026-12-25 | headless ares v148, vk | `su_rate.py run runs/su/rate 4 5000` | 505 | same 23 plans, old and new menu |
| 2026-12-25 | same | `su_rate.py run runs/su/rate_short 4 5000` | 11 | no jump kick |
| 2026-12-25 | plain | `su_chain2.py runs/su/chainp21.json 150 21` (21 to 24) | 21 to 24 | 57 heads with speed at poll 2276 |
| 2026-12-25 | vk | `su_rate.py run runs/su/rate_early 3 5000` | 1 to 3 | several early heads |
| 2026-12-25 | vk | `su_rate.py run runs/su/rate_best 5 5000` | 7 | class -3 head |
| 2026-12-25 | vk | `su_rate.py run runs/su/rate_two 5 5000` | 11 to 14 | class -2 on several heads |
| 2026-12-25 | vk | `su_rate.py run runs/su/rate_final 5 5000` | 8 | **the chosen head** |

## Conclusion
Not disproved. The setup is 35 VI shorter at the derail than in hit 2. It derails in 21 of 21 random plans, and 6 of 21 survive, about as often as with the old head (5 of 22).
Next: run a copy of the hit farm on this head and compare key hits and survival per 1000 plays with the old head.

## Review (skeptic, 2026-12-25, evening)
Scripts `verify/aw_review_*`, logs `runs/aw_review/`. Runs are from power-on in a fresh process with all RAM writes and states blocked, vk build, 5000 VI watched. The stick of my new plans was aimed with the track's own
`su_make.py` (save state, tooling). "Offline" means a calculation, no game.

| Claim | Verdict | Evidence |
|---|---|---|
| Derail at VI 4976, 35 VI before hit 2 | **holds** (L4 for the derail) | 20 of 20 new random plans, seed 4242, none equal to the track's: all derail at 4976 (`s5_rev_*.txt`) |
| About 6 of 21 survive | **holds** | 8 of 20 here, 14 of 41 together. The old head had 5 of 23. The samples are too small to say which is better |
| Castle Grounds at VI 5134 to 5138 | **weaker** | 6 of my 8 survivors: 5134 to 5137. The other two came back after 72 and 1224 VI of standing still and arrived at 5204 and 6356 |
| Menu saves 12 VI, no kick about 18, chain 6 to 13 | **holds** | recounted from the logs of `runs/su/rate*`. The table above matches them. Five of the track's runs replayed, see the note below |
| None of the 155 plays changed the save block | **refuted** | 153 did not, 2 did: `rate_best/best_700_9` and `rate_two/two_1303_1`. Replayed: flags 52975ad7 and 5ad762d9 |
| Movie's exit with the glitch: no solution for any speed | **weaker** | true for his place at z -6503. False as written, see below |
| First bad pan at 2291 does not work | **not checked** | the track says itself: 5 tries on one head. Too few to call it impossible |
| One quarter step crashes, no pause menu fails | **not checked** | 3 plans and 1 plan. Read only: the crash comment is in `mario_actions_moving.c:676` |
| Key hits at the new list end | **not checked** | open, as the track says. This is a beginning, not a run |

**The two changed save blocks** are no use as they are. In both a runaway task writes 4096-byte rows over large parts of memory, the level number turns to junk and the game stops for good. Still, the sentence in the table must go.

**The dropped exit.** `su_lat.cpp` says "any starting place", but it tries only 460 of 4096 facings, and `su_two.cpp` only -6264 to -200. I ran a copy of `su_two.cpp` with all facings (`verify/aw_review_two.cpp`, offline):
- From his real place (x 1351 or 1115, z -6503): 83 million speed plans. The far pan alone is possible, but never together with the fast exit. So the track's result stands there.
- From z -6100 or -6003, the other half of the elevator: solutions with both, by the track's own tests. Example: speed -6,574,623, last jump at movie poll 2240, facings -17208 then -15544, camera x -95,221. None at z -6150, -6253 or -6300.
- Not shown: that he can get there with that speed. The jump chain needs the edge at z -6553 behind him, so this may well be impossible. The turn to -17208 and the frames for it were not checked either. **L1 at best, a lead and not a result.**
- By the track's numbers this exit would be 60 polls faster (about 120 VI), so it is worth one look.

**Note on the repeats.** Same derail frame, same outcome and same Castle Grounds frame in 5 of 5: `final_800_1`, `final_800_11`, `old_505_15`, `new_505_17`, `short_11_0`.
