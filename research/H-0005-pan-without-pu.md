---
id: H-0005
title: Headset pan overrun from a far sound source, without parallel universe speed
level: L1
version: us
status: dead
time_saved_estimate: 0
---
Levels: the evidence that nothing gets far enough is L1 (source) plus logged runs. "Dead" is a source argument backed by
samples, not a proof over every input. It covers the title, file select, Castle Grounds, the castle, VCUtM, BoB, WF and PSS.

## Claim
While Mario stays in the normal map, some object, stale pointer or garbage position gives a sound a pan low enough to
start the headset overrun of H-0001 early in a fresh file.

## Prior art
`prior-art.md` idea 3 is this lead. H-0001 has the overrun, H-0002 the parallel universe trigger. No published example of a
non-Mario source was found in the notes already in `research/`. No new web search was made for this file.

## Code path
**What is needed (US)**
1. `external.c:1200` `pan = 0.5 + x / (6 * absZ)` is only reached when |x| and |z| are both clamped to 22000. (L1)
2. Sound effect channels mix the pan with weight 127/128, so the note gets 0.0039 + 0.9922 * pan. The real condition is
   camera-space **x <= about -79,824 with |z| >= 22,000**, a distance of at least 82,800. H-0001's -79,200 is before
   mixing. (L1, checked by the forced control below, L2)
3. **The positive side never works.** For x >= 0 the test is `absX >= absZ` (`external.c:1187`), so two clamped values take
   the "far right" branch and pan stays at 0.667. For x < 0 the test is `absX > absZ` (`:1190`), which fails on the tie.
   An earlier estimate in this work (x above about +1.6 million wraps the s8 cast) was wrong; the control showed it.
4. Beyond 22,000 the sound still plays: intensity is 0 but the volume is `1 - volumeRange`, not 0. (L1; L2 in the control)

**Where a sound gets its position (all L1)**
- An object's `header.gfx.cameraToObject`: `spawn_sound.c:64,70` and direct calls in `mario*.c`, `interaction.c`,
  `level_update.c:908`, `sound_init.c:191`, and five behaviour files.
- `gGlobalSoundSource`, always 0,0,0 (`external.c:344`), pan 0.5.
- NULL only through an unused flag of `play_menu_sounds_extra` (`sound_init.c`); the title head never sends that flag.
- No other vector is ever passed.

**Stale and uninitialised values (L1)**
- `gObjectPool` is a static array, so a stale pointer always lands on the same field of another slot: a real position.
- `unload_object` stops sounds already in the banks (`spawn_object.c:193`), not requests still queued that frame. That is a
  real stale-pointer bug, but it reads a bounded value.
- New objects keep the previous slot's `cameraToObject` until first drawn, and `gfx.pos` starts at -10000 on each axis
  (`spawn_object.c:288-290`). Both are far too close.
- `cameraToObject` is written only in `rendering_graph_node.c:827-829`. Scale does not touch the translation row, so |x| can
  never exceed the camera-to-object distance.
- A throw matrix left pointing into the per-frame graphics pool would be garbage. `obj_orient_graph`
  (`obj_behaviors.c:209`) makes such pointers, but they are cleared after drawing, and the warp timers leave no frame where
  the object survives with a stale one. Read from source only, not tested in the emulator.

**How far objects can go (L1)**
- `cur_obj_move_using_vel_and_gravity` stops moving anything past 12,000 on any axis (`object_helpers.c:1827-1849`). Birds,
  the intro Lakitu, fish, flames, shells, coins and particles use it.
- `cur_obj_move_xz` refuses moves out of bounds. `object_step` turns an object round when there is no floor.
- Movers without either check (amps, Bullet Bill, Mr. I shots, bomps, butterflies) have timers or return home, at 7 to 40
  units a frame.
- A distance of 82,800 needs over 2,000 frames at 40 units a frame with no check at all. Nothing found does that.

**Other sources of pan (L1)**
- Channel, layer and drum pans are u8 / 128. All 34 sequences were decoded: values and mix weights stay in range.
- NaN is not usable: the game enables the invalid-operation trap (`osInitialize.c:80`), so console would crash first.

## Disproved if
Every sound position comes from a source whose camera-space x is bounded well above -79,824 in the early levels, and logged
runs show no pan outside 0 to 1. Both hold.

## Search budget
3 hours of machine time. About 40 minutes of runs used.

## Experiments
Engine: headless ares v148, CPU interpreter, `runs/castle_headset.json` (headset, power-on, input only) as the start.
"Forced" means RAM was written: research only.

| Date | Engine and version | Command | Seed | Result |
|---|---|---|---|---|
| 2026-12-25 | ares v148, input only | `far_natural.py runs/castle_headset.json runs/far_natural_headset.json 1 400` | 1 | Power-on, title, file select, intro, 400 random frames. 105,629 note pans, 0.0 to 0.992, none out of range, no NaN. |
| 2026-12-25 | ares v148, input only | `far_seeds.py runs/castle_headset.json runs/far_seeds_grounds.jsonl 2 9 600`, then `far_seeds_grounds2.jsonl 101 105 1200` | 2-9, 101-105 | Castle Grounds, random input. None out of range. |
| 2026-12-25 | ares v148, forced level entry | `far_seeds.py ... far_seeds_levels1..4.jsonl` | 1, 11-13, 21-22 | 27 runs, 15 levels, 1,006,617 note pans, 0.0 to 0.992, none out of range. |
| 2026-12-25 | ares v148, forced sound position | `far_control.py runs/castle_headset.json runs/far_control.json` | none | x -79,700: pan -0.0991, no bad index. x -79,950: pan -0.1009, bad index on game frame 2, game stops polling after frame 4. x -90,000 with z 10,000, and x +90,000 to +1,640,000: never bad. |

Totals from `far_summary.py`:
- Input only: 14 runs, 12,920 game frames, 328,324 note pans (247,244 with the headset effect).
- Extremes of 0.0 and 0.992 come from menu sounds and music that set their own pan. Among sounds placed in the world the
  range was 0.237 to 0.762.
- Farthest object from the camera: 21,548 on file select (almost all depth), 19,318 in Castle Grounds, 21,586 in any forced
  level. The need is 82,800.
- NULL position pointers appear only at VI 1, before the audio code is initialised.

**Failures and limits**
- The first control run hung at x -79,950 because the script waited for controller polls that had stopped. Fixed with a limit.
- The first castle run used the wrong entry node and left for PSS after 43 frames. Repeated with node 0.
- Random input never made the Castle Grounds birds take off, so their 12,000 limit is from source only.
- WDW, THI, TTC, RR, LLL, DDD and the Bowser 2 and 3 arenas were not run.
- The skeptic agent was not run on this file.

## Conclusion
Dead for the early game. The farthest thing seen is about a quarter of the distance needed, and the source gives every
mover checked a limit. The bad pan needs Mario himself (or something moving at his speed) about 82,800 units from the
camera, so the cheap route is still H-0002. Reopen only if something is found that writes a camera-space position other than
the renderer, or that moves an object past the 12,000 limit.
