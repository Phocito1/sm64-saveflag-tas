---
id: N-07
title: Save-flag route played to the end, with real movement
level: L2 for the demos in this file (forced junk). The same route with an input-only write is L4 in one emulator build, see Review
version: us
status: GO for the payoff, upheld. An input-only write now exists (N-06 hit 2), but its 70 s stand-still eats the gain
time_saved_estimate: 40 to 52 s against the published US movie in the same build with forced junk; the real input-only run is 12.4 s slower
---
# N-07 Is the save-flag route worth anything?

2026-12-25. US ROM only, headless ares v148 with real pictures (`external/n64headless_vk`). No skeptic check yet.
VI = video frames from power-on (60 per second here). Poll = controller read (30/s). **This is not a run and not a faster run.** The junk write is forced.

## Answer
- **Yes.** The whole route was played: power-on, headset menu, real survived derail in VCUtM, forced junk, moat, grounds, lobby, key door, stairs, Bowser in the Sky, Bowser 3,
  Grand Star, credits. No moved Mario, no save state in the final replays.
- Grand Star at VI 13179 (moat full) or 13055 (moat drained). Baseline 15985. **46.8 s and 48.8 s faster**, with simple play and long text boxes left in. GO line was 30 s.
- The open problem is unchanged: no input-only write reaches the save flags (N-01, N-04, N-05).

## Claim
Junk over the save flags of file A right after a real derail lets controller input finish the game at least 30 s before the US 1 Key baseline.
**Disproved if** the played route is not faster at all (STOP), or part of it cannot be played. **Budget** 2.5 hours, at most 4 emulators.

## What was forced
- One write of 0x20 bytes at physical 0x207700 through 0xA0207700, after VI 5013 (poll 2312), the first video frame with an oversized DMA of trigger k = 0
  (first line of `runs/rsp_vc_survivors.jsonl`). The derail itself is real and comes from input. `route_demo.py` checks that it happens at the same VI and poll.
- The bytes are Python `random.Random(seed).randbytes(32)`, first seed with key 2, the wanted moat bit and 70 or more stars. **So they were picked, see "Other junk".**

| Demo | Seed | Bytes | Flags word | Stars |
|---|---|---|---|---|
| moat full, `runs/route_demo.json` | 0 | cd072cd8be6f9f62ac4c09c28206e7e35594aa6b342f5d0a3a5e4842fab428f7 | ac4c09c2 | 73 |
| moat drained, `runs/route_demo_dry.json` | 3 | fd3feb3c9250b7974a9b528b69636321a461b55ef55b7beafd809a9a9e925b79 | 4a9b528b | 79 |

Save states were used while building (L2). The final replays use none.

## Milestones (VI / poll)
| Point | Baseline | Moat full | Moat drained |
|---|---|---|---|
| Enter VCUtM | 4209 / 1918 | 4209 / 1918 | 4209 / 1918 |
| Derail and forced junk | none | 5013 / 2312 | 5013 / 2312 |
| Back at Castle Grounds | 5051 / 2331 | 5175 / 2393 | 5175 / 2393 |
| Out of the moat (on the ramp) | not used | 6152 / 2867 | 6050 / 2816 |
| Lakitu text on the bridge | not used | 6780 to 7252 / 3181 to 3417 | 6654 to 7126 / 3118 to 3354 |
| Castle lobby | 10902 / 5165 (from DDD) | 7468 / 3525 | 7344 / 3463 |
| Key door | 11033 / 5215 | 7895 / 3723 | 7771 / 3661 |
| Upstairs (area 2) | 11405 / 5401 | 7971 / 3761 | 7847 / 3699 |
| Bowser in the Sky | 12050 / 5720 | 9244 / 4394 | 9120 / 4332 |
| Bowser 3 | 13760 / 6560 | 10954 / 5234 | 10830 / 5172 |
| Last input | 15979 / 7657 | 13173 / 6331 | 13049 / 6269 |
| **Grand Star cutscene (act 0x1909)** | **15985 / 7660** | **13179 / 6334** | **13055 / 6272** |
| Credits start | 17467 / 8401 | 14661 / 7075 | 14537 / 7013 |
| Faster than baseline | | 2806 VI, 46.8 s | 2930 VI, 48.8 s |

- Baseline = US 1 Key movie with the headset menu in front (`m64lib.headset()`), measured again in the same build: `base1_miles.txt`, `base2_miles.txt`, identical.
- Both demos were replayed twice from power-on in fresh processes: `demo_wet2_junk_1/2.txt`, `demo_dry_junk_1/2.txt`. Same milestones each time, credits reached.
- **Control** (same input, no junk): `demo_wet2_none_1.txt`. Same derail, same lobby, then a text box at the key door at VI 7895, the moment the demo opens it. Mario never goes upstairs.
  The drained control (`demo_dry_none_1.txt`) is weaker: without junk the moat is full, so it goes wrong in the moat already.
- An earlier, slower full version (VI 13337) also passed twice, with a control that fails at the door: `demo_wet1_*.txt`.

## How each part is played
1. **Moat full:** swim under the bridge to the east side and walk up the ramp near (3900, -4500). I picked it from the height map and did not search for a shorter way out.
2. **Moat drained:** the landing pit still holds water up to y -800. Swim to its south wall, water jump onto the moat floor (y -511), long jumps to the same ramp. About 50 polls quicker.
3. East lawn, bridge, Lakitu text, front door, Bowser text in the lobby, stairs, key door. Scripted play.
4. **Upstairs:** the baseline's own input after the door still works (same start position and camera), including its backwards long jumps.
   With 50 or more stars the 50 star door stops Mario for about 250 polls (measured in the first build). Pressing A just before it carries him through it at speed instead.
   Then scripted jumps to the third floor, the 70 star door, and the stairs (not endless with 70 stars).
5. **Bowser in the Sky and Bowser 3: the baseline's input, unchanged**, from its poll 5720. In the first build positions stayed within 0.7 units of the baseline at the checked polls,
   although the random numbers differ. It worked in every finished build. This part is someone else's TAS (rcombs' US resync of the 1 Key movie), not ours.

Not played: the basement way (moat door, then the key 1 door). It was not needed.

## Other junk (robustness, L2)
Built from the Castle Grounds save state, with other junk put in at poll 2401. One run each; only v2 was also replayed from power-on (below). `play_v*.txt`, `variants.txt`.

| Case | Start | Stars | Key bit | Moat | Grand Star VI | Faster by |
|---|---|---|---|---|---|---|
| v1 | 0x2076F0 | 18 | 5 only (door has to be unlocked) | full | 12846 | 52.3 s |
| v2 | 0x2076F8 | 48 | 5 only | drained | 12723 | 54.4 s |
| v3 | 0x207708 | 85 | 5 only | full | 13475 | 41.8 s |
| v4 | 0x207700 | 70 | 5 only | drained | 13351 | 43.9 s |
| v5 | 0x207700 | 66 | 5 and 7 | full | **failed** | stuck at the 70 star door |

- **Under 50 stars was the best case (2 of 2)**: the baseline's upstairs input then works to the end. Many stars are a handicap, not a help.
- **50 to 69 stars is not solved.** The 50 star door reacts, but the 70 star door stays shut. It needs a fast jump past that door like the
  baseline's wall kicks. I tried to get that speed after the 50 star door (15 variants of wait, stick and Z): Mario either stopped or fell to speed 92. Not solved.
- **From power-on, once each**, junk forced at the derail, credits reached:

| Movie in `runs/route/` | Trigger | Junk | Grand Star VI | Faster by |
|---|---|---|---|---|
| `demo_v2po.json` | k 0 | v2, start 0x2076F8 | 12722 (12723 while building) | 54.4 s |
| `demo_k12.json` | k 12 | as the full moat demo | 13179 | 46.8 s |
| `demo_k15.json` | k 15 (derail at VI 5019) | as the drained demo | 13059 | 48.8 s |

  So the route does not depend on one trigger. The movie has to be rebuilt per trigger and junk (`route_play.py`, about 2 minutes each).
- Odds for uniform random bytes (`route_odds.py`, `odds.txt`), given that key 2 is set (about 0.75):

| Start | under 50 | 50 to 69 | 70 or more | moat drained |
|---|---|---|---|---|
| 0x2076F0 | 1.00 | 0 | 0 | 0.50 |
| 0x2076F8 | 0.80 | 0.20 | 0 | 0.51 |
| 0x207700 | 0 | 0.25 | 0.75 | 0.49 |
| 0x207708 | 0 | 0 | 1.00 | 0.50 |

## What is slow in the demo (estimate, not played)
The Lakitu text takes 236 polls (7.9 s). Long idle spots on the lawn and stairs also remain. A polished version could be some 10 s faster. This was not a goal here.

## Limits
- L2 only. The write does not exist by input. N-04 puts blind search at about 1000 hours per hit and ten times that for a surviving one. This work changes only the value of a hit.
- Three of the 17 triggers were played (k 0, 12, 15).
- A real hit would write picture or sound bytes, not uniform random ones, and possibly at another moment.
- One emulator. The derail and its survival rest on ares behaviour (N-04).
- The baseline here is the older US movie, not the published JP TAS (4:18.983). Do not compare these numbers with that time.

## Failed attempts
- First lawn path walked off a ledge into the moat; later ones slipped off the shore near (3400, -500) and beside the bridge. Way points moved.
- Front door reached in a long jump: bonk. Opening the 50 star door the normal way: about 250 polls lost. `play_v5.txt`: see above.
- Trying to clip the 50 star door with Z or B: mostly stopped by the door.

## Files
`scripts/route_lib.py`, `route_geo.py`, `route_start.py` (derail, junk, state), `route_play.py` (plays the route, writes the movie), `route_demo.py` (power-on replay), `route_baseline.py`, `route_odds.py`.
Logs and pictures in `runs/route/`: `wet2_keydoor.png`, `wet2_bowser3.png`, `wet2_grandstar.png`, `wet2_credits.png`, the same for `dry_`.

## Decision
**GO** on the payoff: 46.8 s for the main demo, 41.8 s for the worst finished case (v3, built from a state), both over the 30 s line. The route is worth having only if a real write is found.
**Next:** N-06 (pair pictures and sounds offline) decides whether a write can be searched for at all. If it finds one, rebuild from that trigger. Before that, solve the 50 to 69 star case.

## Review
Skeptic, 2026-12-25. Own replay code `verify/ext_review_route.py` (nothing from `route_*.py`), logs `runs/ext_review/`.
**Verdict: stands. The saving is about 2 s smaller than stated, and "no input makes the write" is no longer true.**

**Reproduced from power-on**
- `route_demo.json` with its junk: derail VI 5013, Grand Star VI 13179, credits 14661. Without: same derail, text box at the key door at VI 7895, never upstairs (`wet_file.txt`, `wet_none.txt`).
- `route_demo_dry.json`: Grand Star 13055. Without junk it fails in the moat, as stated (`dry_file.txt`, `dry_none.txt`).
- The file holds only controller input. My replay does one RAM write, the 0x20 junk bytes, and loads no state. Mario is not moved.

**Time**
- Same method (Grand Star, video frames from power-on) and same build. My baseline run gives 15985 too (`base.txt`).
- But that baseline carries our headset menu, which only the glitch needs. The published US movie without it reaches the Grand Star at VI **15858** (`plain.txt`), 127 frames (2.1 s) earlier.
  Against that movie the demos save **44.7 s** (moat full) and **46.7 s** (drained); the range 41.8 to 54.4 becomes 39.7 to 52.3.

**Other junk, not picked by me for effect**
- Demo input unchanged with `random.Random` seeds 101, 102, 103 at 0x207700: 0 of 3 finish. All three drain the moat, and the input is for a full one. The input must be rebuilt per junk, as the file says.
- Rebuilt with the author's player, junk forced at the derail, then replayed with my code:

| Junk | Start | Stars | Grand Star VI |
|---|---|---|---|
| seed 101 | 0x207700 | 70 | 13351 |
| seed 102 | 0x207700 | 75 | 13055 |
| seed 103 | 0x207700 | too few for the 70 star door | **failed there** |
| seed 104 | 0x2076F0 | 18 | 12846 |
| the real bytes of N-06 hit 3 | 0x2076F0 | 12 | 12846 |

  4 of 5. Real hits so far start at 0x2076F0, where the 70 star problem does not occur.

**With a real input-only write (L4, one build)**
`runs/ext_review/hit2_full.json` joins N-06 hit 2 to this route with no RAM write: Grand Star VI 16601, credits 18083, 2 of 2 from power-on, stereo control fails. It is 743 frames (12.4 s) slower than
the published US movie because the game stands still for 4180 frames after the write. A hit that goes on at once would be about 57 s faster (arithmetic, not a run).
It does not reproduce in BizHawk Ares64 or with our interpreters (N-06 Review), so do not call it robust.

**Not checked:** triggers k 12 and 15, the odds table, the baseline movie's own timing on console.
