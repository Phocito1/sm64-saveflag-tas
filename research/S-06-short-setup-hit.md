---
id: S-06
title: A save-flag hit on the shorter setup (derail at VI 4976)
level: L4 for the write into the save flags at VI 4976 (full input from power-on, one emulator build). The game then stands still, so there is no run and no saved time
version: us
status: open
time_saved_estimate: 35 video frames (0.58 s) if a hit with the door open, the moat drained and fewer than 50 stars goes on. None yet
---
# S-06 A save-flag hit on the shorter setup

2026-12-25 and 26, 3 hours. US ROM only. VI = video frames from power-on (about 60 per second). Poll = controller read (30 per second).
**This is not a faster run.** No skeptic check: this track may not start agents.

## Claim
Starting from `runs/su/prefix_best.json` (S-05), controller input alone can write a useful word into the save flags at VI 4976 (v3: 5011), and the game goes on.
**Disproved if** the list ends of this buffer reach no row that can jump into the resampler and write near 0x2076E0 to 0x207708, or if the budget gives no key hit from power-on.
**Budget** 3 hours, at most 6 emulator processes. During some short tests one or two more ran for a few minutes.

## Answer
| Part of the claim | Result | Level |
|---|---|---|
| The buffer reaches useful rows | yes, no odd-VI plan needed | L2 |
| Save flags written at VI 4976, 35 VI before v3 | yes: flags a58c638c (upstairs door open, moat drained, 112 stars), power-on, fresh processes, input only | L4, one emulator build |
| The game goes on after that write | from save states yes, **from power-on no** | L2 |
| A hit that can beat v3 (door, moat, fewer than 50 stars) | **no hit**. Four such picture groups are known, but only with rare sounds | L2, offline model |

The hits with 112 stars could not beat v3 even if they went on. From 50 stars the way upstairs costs 245 to 295 polls more (S-02), which is about 490 to 590 VI, against a gain of 35 VI.

## The key hits
Picture `da4f5852`, list end 0x1D54D0, first write 32 bytes at 0x207708. 

Checked twice more with `verify/replay_inputonly.py` (`runs/sh/key_4976_full.json`, logs `key_4976_a.txt` and `_b.txt`): flags 0 before, a58c638c at VI 4976, poll 2294, both times. I stopped both replays during the stand-still.

| File in `runs/sh/po/` | From power-on | Second task starts at | After the write |
|---|---|---|---|
| `hits.76_0` to `_5` | flags a58c638c at VI 4976 | 0x1D7BF0 | stands still to the end of the watch: 5196 VI (three inputs), 696 VI (three) |
| `hits.121_18`, `_19`, `_20` | same | 0x1D7D80 | stands still for 696 VI (watch limit) |

- The nine inputs share one picture, one list end and one write, so they are **one find, not nine**.
- S-04 recipe from power-on on four of them (`scripts/sh_poafter.py`): C buttons one poll after B, R released at tail index 54, 55 or 56, C buttons two polls after. 20 plays, 20 kept the flags, **0 went on**. The second task started at the same address every time.
- From states, two other sounds with the same write went on: second task at 0x1D80A0 or 0x1D8870, with a C button at index 55 or with no change at all. From power-on these inputs end the list at 0x1D5500 or 0x1D5508 and miss the flags (10 of 10 plays).
- Of the key hits from states that I played from power-on, 9 of 34 still wrote the flags. The others ended the list elsewhere.
- So what must change is the sound before the write, and it has to be searched from power-on.
- A direct search from power-on (`scripts/sh_podirect.py`, late C patterns on four tails, seeds 1 and 2, `runs/sh/podirect.*.log`): 112 plays, 13 went on (116 per 1000), 3 had the right list end, **0 key hits**. It ran only 12 minutes.

## Why states and power-on differ
| Test | List end equal | RSP state equal |
|---|---|---|
| Ordinary build against vk build, both from power-on | 13 of 13 | |
| Save state against power-on, first set | 10 of 13 | |
| Second set | 8 of 12 | 8 of 12 |
| With more plays | 10 of 16 | 10 of 16 |

Two seeds of searching for a better start state found nothing better. A state hit is therefore a lead and not a hit.
The flag "alive" from a state is not reliable either: 2 of 3 calibration tails that were "dead" from a state reached Castle Grounds from power-on (VI 5134 and 5154).

## Calibration (step 2), from save states, L2
308 derails, seeds 1 to 5 (`scripts/sh_calib.py`, `runs/sh/calib.*`), plus 6160 late sounds.
- List ends: 99 values from 0x1D50A8 to 0x1D5520 (picture rows 189.2 to 190.9). 6152 of 6160 are in this buffer. Most common: 0x1D5430 (12 %) and 0x1D5410 (11 %).
- 183 of 308 first tasks wrote outside the audio heap, mostly 32 bytes at an address made of picture colors. The offline model gave the right first write in 305 of 308.
- 461 different RSP states. Two of them make up 25 % and 18 %.
- About 12 to 15 new write addresses per picture and state, spread evenly over 16 MB.

| Rate per 1000 derails | Value |
|---|---|
| Game goes on (60 VI watch, from a state) | 260 (80 of 308) |
| First task writes outside the audio heap | 594 (183 of 308) |
| Save block changed at all | 13 (4 of 308); the one I looked at was a 1 MB spray |
| Key hits in calibration | 0 |

## Search
**The picture depends on the camera place when R is pressed**, and only slightly on the plan. So I stopped playing whole plans and drew only the picture (`scripts/sh_render.py`, `sh_fast.py`; save state and RAM writes, L2 tooling).
- 9 ms per picture against about 1.5 s. The template check gave the real picture back in 19 of 20 cases.
- **It is not exact.** The focus of the camera also depends a little on the camera place, and I left that out. One interesting picture (`ee730544`) could not be reached by any of 83 plans at the same camera place. Every place has to be checked with real input.

| Search | Different pictures | Places that write a key bit | With door, moat, under 50 stars |
|---|---|---|---|
| Played whole, offline scan with up to 60 RSP states | about 6,000 | 11 | 3 |
| Drawn, 2 most common states | 303,018 | 5 | 0 |
| Drawn, 4 states | 66,548 | 1 | 0 |
| Drawn, 10 or 12 states | 53,061 | 5 | 1 |
| Drawn, near known places | 13,790 | 52 | 13 |

"Places" counts neighbours of the same find more than once. "Near" starts from camera patterns of known places and changes one to three presses: 52 of 13,790 (0.4 %) are places again, but nearly all with the same flags word.

### Steering the sound (from save states)
| Pictures | Variants | Late sounds | Key hits | Per 1000 sounds |
|---|---|---|---|---|
| The group of da4f5852 (flags a58c638c or a78c638c, 112 to 121 stars) | 43 | 1599 | 51 in 9 variants | 32 (a variant stops at 6 hits) |
| The group of ea3ac6ea (door, moat, 20 or 26 stars) | 201 | 649 | 0 | 0 |
| Others, second script | 66 | 352 | 0 | 0 |
| First script, 2df0e69a, 1bf594d5, d1229f85 | 626 | 2737 | 0 | 0 |

The pictures with door, moat and few stars need sounds that hardly ever come:

| Picture | List end | RSP state | Flags | Stars | Problem |
|---|---|---|---|---|---|
| ea3ac6ea and 5 neighbours | 0x1D53F0 | 47f6a | ffffffff or fb34ffff | 20 or 26 | state seen in 2 calibration variants only, 0 times in 300 sounds at this camera |
| a444f381 | 0x1D50F0 | cd992 | 172076fd | 37 | state share about 0.25 % |
| d1229f85 | 0x1D5378 | 8154f | 2d627ab0 | 20 | state share 0.27 % and a rare list end |
| 385b3a4b | 0x1D5188 | 00c35 | 70f193de | 24 | very rare list end |

Both common states also hit on picture ee730544 (55 stars, door and moat, 0x1D53F0, the best list end so far), but its picture is one that real input did not give. Three neighbours with the same flags were not checked with real input.

## Failures and mistakes
- **Wrong start state.** For about 5 minutes I steered with a head state whose list ends fitted better but whose RSP states were wrong. Those plays are in `runs/sh/bad_head/` and count for nothing.
- The camera place was first read from the wrong field (it follows Mario), so the first scan estimates were wrong.
- The renderer matched 0 of 16 pictures at first: it read the framebuffer one game frame too early.
- A steering script tested the wrong RSP states for its first runs (seeds 71 to 73). Those are also in `bad_head`.
- Plain farms gave no key hit in about 6,000 pictures, only large sprays (about 1 % of derails). Sprays do not count.
- 47f6a hint (use the sounds of the one calibration variant that had this state): no effect, and the late early sounds moved the picture.

## Experiments
| Date | Engine | Command | Seed | Result |
|---|---|---|---|---|
| 12-25 | ares headless vk, states | `sh_calib.py` | 1 to 5 | calibration table |
| 12-25 | same | `sh_farm.py`, `sh_scan.py` | 11 to 15, 24, 25, 31 to 34 | about 6,000 pictures, 0 key hits, 11 places |
| 12-25 | same, RAM writes | `sh_fast.py` | see `runs/sh/fast.*.log` | search table |
| 12-25/26 | same, states | `sh_steer.py`, `sh_steer2.py` | 61, 62, 74 to 78, 91 to 94, 121 | steering table |
| 12-25/26 | ares headless vk, power-on, input only | `sh_check.py`, `sh_poafter.py`, `sh_podirect.py` | 1 | `runs/sh/po/` |

## Not done
- No full run, no stereo control, no replay with `verify/replay_inputonly.py`: there is no surviving hit to use them on.
- No second core and no console.

## Conclusion
The shorter setup can hit the save flags 35 VI earlier than v3, by input alone. That part is shown for one picture. It is not a run: this write is followed by a stand-still, and with 112 stars it would be slower than v3 anyway.
The open part is a picture with door, moat and under 50 stars that works with one of the two common RSP states. In about 370,000 drawn pictures with those states I found two or three independent groups, none with few enough stars.

**Next experiment**
1. Make the renderer exact (model the camera focus as well) and draw several million pictures with the two common states. Drawing runs at about 130 to 250 new pictures per second on six processes, next to S-01.
2. Go from each group to its neighbours at once (`sh_fast.py ... <picture>`), and check each with real input (`sh_which.py`) before steering.
3. Search the late sounds from power-on (`sh_podirect.py`, about 8 s per play with 4 processes), not from states.

## Review (skeptic, 2026-12-26, 1 AM)
Scripts `verify/sh_review_*`, logs `runs/sh_review/`. "Replayed" = from power-on in a fresh process, all RAM writes and states blocked, real pictures, watched to VI 10300 (5320 after the write) unless noted. No web search, no second core.

| Claim | Verdict | Evidence |
|---|---|---|
| Flags a58c638c at VI 4976, input only, L4 for the write | **holds** | `key_4976_full.json` replayed twice, equal results (`key_a.txt`, `key_b.txt`): derail 4976, poll 2294, first write 32 bytes at 0x207708. Same with 8 MB (`key_exp.txt`, to VI 6500) |
| It comes from the glitch | **holds** | new stereo control (`key_stereo.txt`): no derail, flags stay 0 |
| Works in one setting only | **holds** | with only the CPU or only the RSP interpreter the derail comes, the first write goes to 0xfffff8 and the flags stay 0 |
| Nine inputs, one find | **holds** | all nine replayed: same picture, same first write, all stand still for 5320 VI. The inputs do differ before the derail |
| Changed inputs after the write: 20 plays, 0 go on | **holds, but the test was short** | the logs have 24 plays, not 20, and each was watched for only 400 VI. S-05 and S-07 have games that came back after 413 to 2594 VI. I replayed the 20 that still have an input file for 5320 VI: 0 go on. 32 richer changes on two of the inputs (polls 2294 to 2301, R released, C, A, B, Z, stick; seed 77; 720 VI): 32 keep the flags, 0 go on |
| 9 of 34 state hits still write the flags | **holds** | recounted |
| Direct search: 112 plays, 13 go on (116 per 1000) | **weaker** | 116 plays are logged, but only 86 different inputs. Of those 8 go on (93 per 1000), 3 have the right list end, 0 key hits. Watched for 260 VI only, so late returns are missed |
| Calibration: 308 derails, 80 go on, 4 change the save block, 0 key hits | **holds** | recounted. The other calibration numbers were not |
| About 422,600 different drawn pictures | **weaker** | the sum is right (422,627), but repeats were removed only inside each process, not between them. The true number is lower by an unknown amount |
| Pictures with door, moat and under 50 stars exist | **holds as an offline result (L2)** | 10 different pictures in the logs, in the four groups named above. None was seen with real input and a matching sound |
| Could not beat v3 even if it went on | **holds by arithmetic** | uses the 245 to 295 polls of S-02, which I did not measure again |

**Changing the input right after the write does reach the second derailed task.** With R released at poll 2294 the first write stays and the third task writes at 0xa1cbb0 instead of 0xd7abe0 (`after_hits.121_18_v5`, `rich_1`, `rich_11`, `rich_15`). It did not help here.
The section "Not done" says there was no replay with `verify/replay_inputonly.py`. That contradicts "The key hits" above; the two logs exist.

**Not checked:** the renderer and its 19 of 20 test, the steering rates, the 461 RSP states, the table of states against power-on.
