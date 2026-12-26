---
id: S-01
title: Save-flag hits without the long pause, on two new pictures
level: L4 for the full runs (one emulator, one build, power-on, input only). All searching is L2
version: us
status: confirmed in our build only (L4), reviewed by a skeptic, upheld. Not L5
time_saved_estimate: Grand Star 4824 video frames (80.4 s) before the published US 1 Key movie, same build
---
# S-01 Save-flag hit without the stand-still

2026-12-25. US ROM, headless ares v148 with real pictures (`external/n64headless_vk`), recompilers, 4 MB, empty EEPROM.
VI = video frame (about 60/s), poll = controller read (30/s). Scripts `scripts/fast_*`, logs `runs/fast/`. This track could not start the `skeptic` agent.

## Answer
**Yes, twice.** Two new pictures (b8ef2c8e and 6859f5c9) give a write into the save flags, and the game goes straight on. They use different cameras, plans, list ends and writes.

**Timing method:** Grand Star cutscene (action 0x1909) in video frames from power-on, `verify/replay_inputonly.py`.

| File | Hit | Route after it | Last input | Grand Star | Credits | Power-on replays |
|---|---|---|---|---|---|---|
| **`runs/saveflag_run_fast_3.json`** | b8ef2c8e, input A | S-02's fast route | **VI 11028** | **VI 11034** | 12516 | 2 of 2 equal (`full3_a/b.txt`) |
| `runs/saveflag_run_fast_1.json` | b8ef2c8e, input A | N-07 route | 12427 | VI 12433 | 13915 | 2 of 2 equal (`full1_a/b.txt`) |
| `runs/saveflag_run_fast_2.json` | b8ef2c8e, input B | N-07 route | 12427 | VI 12433 | 13915 | 2 of 2 equal (`full2_a/b.txt`) |
| **`runs/saveflag_run_fast_4.json`** | 6859f5c9, 64 stars | S-02's fast route | 11605 | **VI 11611** | 13093 | 2 of 2 equal (`full4_a/b.txt`) |
| Published US 1 Key movie, no headset menu | none | | 15852 | VI 15858 | | N-07 |
| `runs/saveflag_run_v3.json` (S-02 and S-04) | 3e0aa760 | S-02's fast route | | VI 11024 | 12506 | S-02 |

- fast_3 is 4824 frames (80.4 s) faster than the published movie, fast_1 and fast_2 3425 (57.1 s), fast_4 4247 (70.8 s).
- **Not the fastest file of the project.** v3 is 10 frames faster. The gain of this track is *two pictures that have nothing to do with 3e0aa760*, and a survival that needs no button after the write.
- fast_4 is slower because 64 stars need the long way at the 70 star door. As far as I know it is the first input-only run through S-02's endless-stairs solution, which S-02 had tested with forced junk only (L2).
- The fast route is S-02's work (`scripts/rs_route.py`). Only the hits are from here.

## Hit 1: picture b8ef2c8e
| | Input A | Input B | Input C |
|---|---|---|---|
| File (`runs/fast/po/`) | `farm.355_0.json` | `farm.357_0.json` | `farm.357_1.json` |
| First derail, flags change | VI 5019, poll 2315 | same | same |
| List end | 0x1D1F20 | same | same |
| Write | 32 bytes at 0x2076F0 | same | same |
| Flags word | 3ad27ad9: upstairs door open (0x80), moat drained (0x200), 18 stars | same | same |
| Second task, odd read | from 0x1D7A60 | from 0x1D7BF0 | from 0x1D7740 |
| Longest stand-still after the derail | **31 frames, the normal level change** | same | same |
| From power-on | 2 of 2 alone, 4 of 4 in full runs | 2 of 2 alone, 2 of 2 in a full run | 1 of 1 |

- Three audio tasks derail, then no more. The full replays run 7,898 to 9,297 frames past the derail without a pause over 60 frames.
- Stereo control (24 menu polls differ): no derail, flags stay 0, no Grand Star (`b8_355_stereo.txt`, `full1_stereo.txt`, `full3_stereo.txt`).
- Input A and B differ in 11 polls. One picture and one list end, so the three are **not** independent finds.

## Hit 2: picture 6859f5c9
- `runs/fast/po/farm.374_0.json`. Derail and flags change at VI 5011, poll 2311. List end 0x1D1E20. Longest stand-still 31 frames, 2 of 2 alone and 2 of 2 in full runs.
- The write is big: 6 rows of 528 bytes from 0x207398 to 0x207FF7. It covers the graphics yield buffer, the save buffer, the RSP stack and the start of the graphics pools. No bad effect was seen.
- Flags word 4a17278e: upstairs door open, moat drained, 64 stars.
- Stereo control: no derail, flags stay 0, no Grand Star (`p6_374_stereo.txt`, `full4_stereo.txt`).
- Found by luck in a plain farm play. My offline scan had thrown such places away (limit of 64 written blocks).
- **States predict power-on badly here.** 20 key hits from states (5 alive). 9 inputs were played from power-on: 1 wrote the flags, 1 of those went on. The others ended the list 8 to 24 bytes away.

## Claim
Other pictures than 3e0aa760 can write a door bit into the save flags, and with the right kind of movement plan the later audio tasks end by themselves.
**Disproved if** 8 new pictures hit from power-on and all stand still, or 40 emulator-hours give nothing.
**Budget** 4 hours, 40 emulator-hours, 10 emulators. Used about 4 hours and roughly 35 emulator-hours (estimate).

## Prior art
N-06 with its Review, N-07, `rsp-natural-pictures.md`, `rsp-derail-analysis.md`. Read during the work: S-04 (its fast run on 3e0aa760 was finished first, about 8:45 PM) and S-02. No web search.

## What made it work
1. **The pan index of the plan decides survival.** The second task (one video frame later) loads from the note's own pan buffer, and the first bad pan index sets the size of that read.
   Index = int((x / 132000 + 0.5) * 10) for the far x of the plan. From states, `census.*.jsonl`: index -1 (all old hits) goes on in 7 of 381, -2 in 10 of 100, **-4 in 38 of 104**, all others 0 to 6 %.
   From power-on with 5200 frames of watching, nine kinds of plan with index -2 or -4: **9 of 21 random derails go on, none came back late** (`survey/`). Index -4: 6 of 10.
2. **The picture hangs on the camera only.** Other plans of the same kind with the same camera inputs gave the same picture in 50 of 60 tries (`runs/tmp/fast_bo.py`); in the fifth
   camera only 2 of 12. So one picture can be paired with the sounds of many plans. Before this I varied only the speed decays of one plan, about 10 RSP states.
3. **Only few RSP states are reachable, and they can be listed.** Four kinds of plan have 19, 84, 102 and 170 known states. For three of them a new variant shows an unknown state in at most 11 % of cases, for the fourth 21 %.
4. **A state belongs to one of the two audio list buffers** (list ends near 0x1D1F00 or 0x1D5600): 0 of 635 were seen in both. Pairs across buffers were false leads.
5. **One sound per variant is enough to learn its state.** Drop it if that state cannot hit, else play up to 90 late C-down patterns. This found the hit within about 90 seconds on 7 emulators,
   after 20 minutes without it.

Pipeline: `fast_pool.py` (plans, no emulator), `fast_calib.py` (reachable sounds), `fast_farm2.py` (pictures and steering), `fast_scan.py` (offline, no emulator), `fast_push.py` (one place), `fast_check.py` (power-on).

## Numbers
Lower bounds: read from the last progress line of each log.

| Step | Count |
|---|---|
| Movement plans with index -4 or -2 | over 11,000 |
| Branches played from states | 39,900 |
| Real derails in them | 34,800 |
| Distinct pictures | about 25,100 |
| Pictures kept and tested offline | about 20,700, 115 million pairs of state and list end |
| Reachable-sound recordings | 13,500 sounds, 670 RSP states |
| Places (picture that can hit) | 13: 4 in the first farm, 8 in the second (5 of these need one very rare state, 5aa5), 1 by luck |
| Places that hit from power-on | **2 of 13** |
| Inputs checked from power-on | b8ef2c8e: 3, all write and go on. 6859f5c9: 9, 1 writes and goes on |
| 3e0aa760, forced arm (one emulator, about 25 min) | 15 key hits checked from power-on: 10 write, 0 go on, all stand still for the full 5200 frames |
| Outcomes with a key write from power-on | 3 flag words. By second task: 3 for b8ef2c8e, 1 for 6859f5c9, 4 or more for 3e0aa760 |

## Failures
- First farms (about 1.5 hours) tested pictures against the wrong list ends and states. 12,180 steering runs, no hit except on 3e0aa760.
- Seven "hits" of the first farm (91668184, ace79058, 75cd3f97, ea2d0407, 9fa9cbe1, 0c402a7e, 63477461) are most likely sprays over large areas. All dead from states, never checked from power-on.
- 8e70c4b1: about 590 variants with free choice of plan never showed a usable state. For its kind of plan the states seem tied to the camera too. Dropped.
- 5de016f1: 750 variants of one plan, no usable state. Not tried again with free plans.
- Raising the limit of 64 written blocks to 6000, with harmless memory not counted: no extra place in 3.3 million pairs. That test still allowed only 64 blocks outside harmless memory, so it would have missed hit 2.
- Late C-up, A, B, Z, or letting go of R: no derail in 12 of 12 tries each (one plan).
- Recording sounds from a later save state changed the RSP state in 3 of 12 cases, all in one kind of plan (5960). This may be part of why states and power-on differ.
- 7566e62a and ae984613 also changed the save block from a state, without a door bit.
- Process limit: for some minutes around 8:20 PM and at a few checks later I ran 11 emulators, one over the limit. Fixed when seen.

## Limits
- One emulator, one build, one recompiler setting. The earlier review found that only this setting reproduces the 3e0aa760 write. **Nothing here was tried on another core, the interpreters, 8 MB or a console.** Not L5.
- Survival was measured on 21 random derails, a small sample.

## Experiments
| What | Command | Seed | Result |
|---|---|---|---|
| Survival by pan index | `fast_census.py` | 11, 12, 13 | index -4 best |
| Farm, first version | `fast_farm.py` | 1 to 3, 21 to 108 | 4 places, 0 new hits |
| Forced 3e0aa760 | `fast_farm.py 3000 82 1 1.0 3e0aa760` | 82 | hits, none goes on |
| Farm, second version | `fast_farm2.py` | 201 to 298 | 9 places |
| Push | `fast_push.py 2000 <seed> b8ef2c8e 0x1D1F20` | 351 to 357 | 3 hits (seeds 355, 357) |
| Push, hit 2 | `fast_push.py 600 <seed> 6859f5c9 0x1D1E20` with `FAST_BLOCKS=500` | 371 to 376 | 20 key hits from states, 1 real one (seed 374) |
| Power-on check | `fast_check.py one <json> <log> [stereo]` | | 31 frames, stereo clean |
| Join, old route | `verify/ext_review_build.py` | | fast_1, fast_2 |
| Join, fast route | `rs_route.py hit runs/fast/po/farm.355_0.json fast355 <out>` | | fast_3 |
| Join, fast route, hit 2 | same with `farm.374_0.json fast374` | | fast_4 |

## Conclusion
The method is not tied to one lucky picture: three unrelated pictures now finish the game. With index -4 plans a random derail goes on about half of the time (6 of 10 from power-on), so the cost now lies in finding a picture that can hit,
about one per 10,000 pictures so far.

## Next experiment
1. Skeptic review of fast_3 and fast_4, then b8ef2c8e inputs A, B, C and 6859f5c9 on the second core of S-03 and on the interpreters.
2. For more pictures: scan the 20,700 stored ones (`runs/fast/pics.*`) again with `FAST_BLOCKS=500`. That needs no emulator and would have found hit 2.

## Review (skeptic, 2026-12-25, night)
Own player `verify/sp_review_play.py` (jobs in `sp_review_jobs.py`), logs `runs/sp_review/`. Every run below is a fresh process from power-on. The emulator library is behind a whitelist: only start, frame,
input list and read calls can be made, so no RAM write, hook or state is possible. ROM SHA-1 checked, blank EEPROM, 4 MB, vk build unless said. VI = video frame. At most 8 emulators.

**Verdict: stands.** All four runs are real, input only, and faster than the published US movie. L4, one build, one setting. Not L5.

| File | Last input | Grand Star | Before the movie (both marks) | Replays | Stereo control |
|---|---|---|---|---|---|
| `runs/saveflag_run_fast_3.json` | 11028 | **11034** | 4824 | 2 of 2 equal | no derail, flags 0, no star |
| `runs/saveflag_run_fast_4.json` | 11605 | **11611** | 4247 | 2 of 2 equal | same |
| `runs/saveflag_run_fast_1.json` | 12427 | 12433 | 3425 | 2 of 2 equal | same |
| `runs/saveflag_run_fast_2.json` | 12427 | 12433 | 3425 | 2 of 2 equal | same (the track had not run this control) |
| Published US 1 Key movie, no headset menu | 15852 | 15858 | | 2 of 2 equal | |

- **Input lint:** only bits that a controller can send, no opposite D-pad directions, no L+R+Start.
- **Stand-still:** 5,200 VI watched for the single hits, 7,898 VI or more in the full runs. Longest pause 31 to 33 VI, always a level change.
- **Outcomes:** the three b8ef2c8e inputs are one find (same list end, same write, same flags; only the later tasks differ), as the track says. With 6859f5c9 that makes two new outcomes.
- **6859f5c9 is a rare hit.** The track left four of its state hits unplayed (`farm.372_1`, `374_2`, `375_1`, `376_4`). I played them: 0 of 4 write. One of them (`372_1`) is the same input as `297_0`, so it is **1 of 12 different inputs**, not 1 of 9.
- **Pan index -4 survives well: confirmed.** 32 random derails of my own choice (seed 777, 5,200 VI): index -4 8 of 16, index -2 4 of 16, no late return.

**Errors found**
- "9 of 21 random derails go on" is wrong. One of the nine (`survey/1_20`) never derailed. It is **8 of 20**. One of those (`1_13`) paused for 76 VI. The -4 number (6 of 10) is right.
- **Extra writes were not mentioned.** The third derailed task writes 32 bytes at physical address 0, where the handler for TLB misses starts, in all 12 surviving plays of the two new pictures that I logged (v3 does not do this). In input A it also writes 32 bytes
  at 0x0F4A08 (main memory pool). No effect was seen up to the credits. What it means on a console was not checked.
- "Three unrelated pictures now finish the game" is right for the hits. The routes are not independent: fast_3 has exactly the input of v3 from Castle Grounds on, 5 polls later.

**Reach (the track had not tested this)**

| Setup | fast_3 (b8ef2c8e) | fast_4 (6859f5c9) |
|---|---|---|
| 8 MB | same Grand Star frame | same Grand Star frame |
| Both interpreters | derails, **goes on**, no write | derails, stops, no write |
| CPU interpreter only / RSP interpreter only | goes on, no write (both) | stops, no write (both) |
| Knob j=4095, 4090 | write kept | write kept |
| Knob j=4000 | write lost, goes on | write kept |
| Knob s=1, p=1 or a=1 (S-03's test build) | write lost, goes on (3 of 3) | write lost, stops (3 of 3) |
| BizHawk Ares64, recompiler | derails, **goes on**, no write | stops, no write |
| BizHawk Ares64, interpreter | derails, **goes on**, no write | not run |

So the new hits are as fragile in their aim as the old one. New and useful: **the survival of b8ef2c8e is sturdy.** Inputs A, B and C go on for 5,000 VI in all three other settings (9 of 9), and A in both BizHawk settings.
Input B even reaches the same list end 0x1D1F20 in the interpreter build, only with another RSP state.
The knob runs were stopped about 240 VI after the derail when the game had gone on, so "goes on" is a short look there.
