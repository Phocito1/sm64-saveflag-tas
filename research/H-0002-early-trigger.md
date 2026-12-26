---
id: H-0002
title: Trigger the audio overrun early (VCUtM and the moat)
level: L3
version: us
status: supported; trigger reached by input in VCUtM and the moat, no code execution or faster run yet
---
## Claim
Backwards long jump speed built on Castle Grounds (or the first castle rooms) can put a sounding object at camera-space
x <= -79200 and |z| >= 22000 with headset mode on, by input alone, much earlier than 4:18.

## Prior art
The published 1 Key TAS starts long jump mashing at about 63 s of its movie on this level (JP). Parallel universe
movement is well documented; sources to be added.

## Code path
- Position used for sounds: `obj->header.gfx.cameraToObject`, set in `src/game/rendering_graph_node.c:827-829`.
- A long jump that hits a wall with forwardVel <= 16, which includes every negative speed, sets speed to 0:
  `src/game/mario_actions_airborne.c:388-426`. Air quarter steps with no floor count as walls, so each quarter step must
  land over a valid floor, in the main map or a parallel one.

## Disproved if
No reachable floor, slope or stair within the first two levels allows the needed speed, or the game crashes on hardware
before the sound plays (float to integer conversion of far positions).

## Search budget
To be set by the movement agent, 6 hours of machine time at most for a first pass.

## Experiments
Full analysis and tables: `research/early-trigger-analysis.md`. Scripts in `search/mov_*.py`, logs in `runs/`.
| Date | Level | What | Result |
|---|---|---|---|
| 2026-12-25 | L1 | Pan threshold and camera derivation (A) | Need camera-space x <= -79,822, \|z\| >= 22000; Fixed camera + R so the camera stays near origin; focus lags only a few frames after Mario moves between two far points. |
| 2026-12-25 | L2 | Forced-position tests in VCUtM and the moat, `search/mov_force_vcutm.py` | A natural Mario sound does get pan <= -0.1 (only his position forced). One diagonal PU alone is not enough without freezing the focus. |
| 2026-12-25 | L1 | Speed/floor solver (B, C), `search/mov_solver.py` | No static floor in Castle Grounds / castle / VCUtM reaches PU speed by long jumps; the gap is x2.5 to x4.2. PU movement needs the rising VCUtM elevator. |
| 2026-12-25 | L3 | VCUtM trigger by input from power-on, `search/mov_vc_farm.py`, verified with `search/mov_verify.py` | 21 distinct triggers (`runs/mov_vc_trigger_list.json`). Earliest bad note vi 5011 (~84 s). Headset: up to 28+ long RSP DMAs. Stereo, same inputs: same bad pans, 0 long DMAs. 4 give only pan index -1; 11 of 21 keep the game running. |

## Conclusion
Supported (L3): the headset pan overrun is reachable by controller input alone, from power-on, in VCUtM (~84 s) as well as in the moat
(~90 s, `research/natural-trigger.md`). It is not yet a faster run (the ending is not reached) and nothing is done with the derailed RSP
yet; that is H-0001 / H-0003. Castle Grounds on its own is disproved as a trigger site (no PU speed without the elevator).
