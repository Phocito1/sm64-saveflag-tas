---
id: S-02
title: Make the save-flag route faster (moat landing to Bowser in the Sky)
level: L4 for the finished files (one emulator), L2 for the tests with forced junk
version: us
status: confirmed in our build only (L4), reviewed by a skeptic, upheld. Not L5
time_saved_estimate: 1399 video frames (23.3 s) against runs/saveflag_run_v1.json
---
## Claim
After the glitch Mario lands in the moat. The way from there to Bowser in the Sky can be done 23.3 s faster than in v1, by input alone.

**Timing method:** Grand Star cutscene (action 0x1909), counted in video frames (VI, 60 per second) from power-on, `verify/replay_inputonly.py`. Poll = controller read, 30 per second.

| File | Start of the run | Grand Star VI | Against 15858 | Level |
|---|---|---|---|---|
| `runs/saveflag_run_v1.json` | hit 2 | 16601 | 743 slower | L4 |
| **`runs/saveflag_run_v2.json`** | hit 2 (`runs/pair_hit_2.json`) | **15202** | **656 faster (10.9 s)** | L4 |
| **`runs/saveflag_run_v3.json`** | start of track S-04 (`runs/saveflag_run_aw_1.json`) | **11024** | **4834 faster (80.6 s)** | L4 |

15858 is the published US 1 Key movie without our headset menu, same build, same method (`research/N-07-saveflag-route.md`).
v2 and v3 have the same input after the landing. v3 only avoids the 4180 frame stand-still. **That trick belongs to S-04**, not to this track: polls 0 to 2390 are copied from its file.

**Limits.** One emulator, one build, one recompiler setting. By the reviewer's finding, only the recompiler setting of our own build reproduces the write behind hit 2.
So this is not L5, and nothing is shown for a real console. The skeptic agent was not run on these files (this track cannot start agents).

## Prior art
`research/N-07-saveflag-route.md` (the route), `research/N-06-pairing.md` (hit 2). No new web search was done, so no trick here is claimed as new to the world.

## Where the time went
| Part (hit 2) | v1, VI | v2, VI | Saved |
|---|---|---|---|
| Moat landing to lobby load | 2169 | 827 | 1342 |
| Lobby to castle upstairs | 503 | 447 | 56 |
| Upstairs to Bowser in the Sky | 645 | 644 | 1 |
| Bowser in the Sky to Grand Star (movie, not touched) | 3935 | 3935 | 0 |

## Code path and what was done
1. **Lakitu text on the bridge: avoided.** It starts only when Mario stands or moves on the ground inside -544 < x < 545, y > 800, -2000 < z < -177
   (`external/sm64/src/game/behaviors/camera_lakitu.inc.c`). In the air it does not start. The top of the bridge rail is wider than this box: a strip about 9 units wide (x -553 to -544) is outside.
   Mario long jumps from in front of the box onto that strip, and long jumps again to the door. The east rail works the same way.
2. **Drained moat:** water jump, double jump, run, single jump, double jump into the west bank near its corner, wall kick along the south bank onto the rim. Landing to rim: 210 polls.
3. **Fence on the rim:** the fence top is sloped. Mario slid on it and lost about 45 polls. A one-poll hop onto the lawn and a long jump at once fix that.
4. **Full moat:** swim with the current, under the bridge to the lake, out at the lake shore near (3400, 750), long jumps to the bridge. Out of the moat 418 polls after the landing.
5. **Lobby:** the welcome text cannot be avoided, but A and B in turn close it in 45 polls. Then long jumps and one jump up the stairs, 84 polls to the key door.
6. **Upstairs, under 50 stars:** the movie's own input, unchanged. Its wait at the 50 star door is needed: the text is what lets it turn its backwards speed around.
7. **Upstairs, 50 stars or more:** pass the 50 star door in a landing action (the door only reacts to walking, `interaction.c`, `interact_door`), climb the tower, open the 70 star door.
   **50 to 69 stars is now solved (L2).** The 70 star door opens for any star count: after its text Mario is idle and still touches it, and `interact_door` lets him in.
   Behind it the stairs are endless, but the strip that moves Mario back is only 154 units wide (z 905 to 1059) and is tested once per poll (`level_update.c`, `check_instant_warp`).
   Backwards long jumps get past that speed. The trick to gain speed: press A only when the next step edge is closer than about three quarter steps, so that each jump lands at once.

## The script
`scripts/rs_route.py hit <hit file> <name> <out file>` reads flags, stars and the moat bit after the landing, picks the stages and writes a full input list with no RAM write.
It uses save states and random search (4 seeds per stage) while building. Good parameters are kept in `scripts/rs_known.json` and tried first.
The seeds are fixed but the stages stop by time, so a second build can differ a little. The finished input file is what counts, and it must be replayed from power-on.

## Disproved if
v2 or v3 does not reach the Grand Star in a replay from power-on, or a replay needs any RAM write.

## Search budget
2.5 hours, started 7:20 PM on 2026-12-25. At most 4 emulator processes.

## Experiments
Engine: our own emulator builds `external/n64headless_vk/libn64.dll` (replays) and `external/n64headless/libn64.dll` (search only).

| What | Command | Result |
|---|---|---|
| v2 from power-on, 2 fresh processes | `verify/replay_inputonly.py` | Grand Star VI 15202, credits 16684, both times (`runs/rs/v2_po1.txt`, `v2_po2.txt`) |
| v3 from power-on, 2 fresh processes | same | Grand Star VI 11024, credits 12506, both times (`runs/rs/v3_po1.txt`, `v3_po2.txt`) |
| Stereo control of v2 and v3 | `verify/ext_review_stereo.py`, then the same replay | flags stay 0, no Grand Star, as expected (`runs/rs/v2_stereo.txt`, `v3_stereo.txt`) |

**Other junk (L2: one forced RAM write).** All five finished while building. mid1 and midB were also replayed from power-on with `scripts/route_demo.py`: same frame, and the same input
without the write fails (`runs/rs/mid1_junk.txt`, `mid1_none.txt`, `midB_junk.txt`, `midB_none.txt`). lowC, wetA and dryD were not replayed from power-on.

| Name | Junk | Stars | Moat | Key door | Grand Star VI | Old route, same junk |
|---|---|---|---|---|---|---|
| lowC | seed 104 at 0x2076F0 | 18 | full | unlocked bit not set | 11690 | |
| midB | seed 41 at 0x207700 | 67 | full | unlocked bit not set | 12279 | |
| mid1 | seed 43 at 0x207700 | 69 | drained | already unlocked | 11617 | |
| wetA | seed 0 at 0x207700 | 73 | full | already unlocked | 11895 | 13179 |
| dryD | seed 3 at 0x207700 | 79 | drained | already unlocked | 11519 | 13055 |

## Failures
- Full moat, slope beside the waterfall: the current there is 28 to the south, as fast as Mario swims. Dropped.
- My first map of the current showed the same value everywhere. It was a wrong read of the force field, corrected from the raw records.
- Water jump straight onto the moat bank: it rises 242 units, not enough.
- Ledge grab on the rim fence: Mario lets go because the top is sloped.
- Turning the backwards speed forward without a text (50 stars or more): every way in the source either stops Mario or keeps the speed negative. The star door cutscene also sets the speed to 0.
- One high jump instead of the movie's two wall kicks under 50 stars: A is ignored there because the game is in C-up mode. The movie's punch is needed.
- First "hits" on the endless stairs were false: Mario had clipped out of the stairs. The test now checks the place of the hole.
- The drained moat search is thin: in the first rounds only 1 of 4 seeds found the climb. It now starts from the known solution.

## Conclusion
The route part is 1399 frames faster and works for every star count tried and for both moat states. What is left in this part is mostly fixed: doors, loading and texts.
A second full search on hit 2 gave the same time again (`runs/rs/r_hit2c.out`), so these methods are used up on it.
With 50 or more stars, upstairs still costs about 245 to 295 polls (8 to 10 s) more than under 50, so hits with few stars are better.

## Review (skeptic, 2026-12-25, night)
Own player `verify/sp_review_play.py` (jobs in `sp_review_jobs.py`), logs `runs/sp_review/`. Every run below is a fresh process from power-on. The emulator library is behind a whitelist: only start, frame,
input list and read calls can be made, so no RAM write, hook or state is possible. ROM SHA-1 checked, blank EEPROM, 4 MB, vk build unless said. VI = video frame. At most 8 emulators.

**Verdict: stands.** v2 and v3 are real, input only, and faster than the published movie by both marks. L4, one build, one setting.

| File | Last input | Grand Star | Before the movie (15852 / 15858) | Replays | Stereo control |
|---|---|---|---|---|---|
| **`runs/saveflag_run_v3.json`** | **11018** | **11024** | **4834 VI (80.6 s)** | 2 of 2 equal | no derail, flags 0, no star |
| `runs/saveflag_run_v2.json` | 15196 | 15202 | 656 VI (10.9 s) | 2 of 2 equal, 4180 VI stand-still | same |

- **v3 is still the fastest file.** The fast hits of S-01 were already joined to this route: fast_3 (VI 11034) and fast_4 (VI 11611). fast_3 has v3's exact input from Castle Grounds on, 5 polls later, so nothing was left to join.
- v2 and v3 differ in 6 polls only, all before the landing. v3 leaves aw_1 at poll 2483. Both as stated.
- **50 to 69 stars is now L4, not L2:** fast_4 has 64 stars from an input-only write and passes the endless stairs, 2 of 2 from power-on.
- With 8 MB v3 gives the same Grand Star frame.
- With the interpreters (both, or only one) the flags stay 0. In BizHawk's Ares64 the game stops after the derail. One extra clock per SP DMA row or per cartridge DMA loses the write.
- v3 with exact audio length reads (knob a=1) wipes game memory and crashes.

**Corrections**
- "Hit 2, only our recompiler setting" still holds, now also for v3 itself.
- The forced-junk table was not rerun. I only checked that its logs exist and show the numbers given (5 of 5 finished while building, mid1 and midB from power-on, their controls fail).
- "These methods are used up" rests on two searches with 4 seeds per stage. That is a search result, not a floor.
