# Natural trigger of the headset overrun

2026-12-25. US ROM, headless ares v148 core. **Input only, from power-on, no memory writes, no state loads in the
verification runs.** Level: L3 for "the audio overrun can be triggered by input". An independent skeptic check on the same day
upheld it (scripts `verify/skeptic_*`) and corrected several details below. Seen in our ares build and in BizHawk 2.11.1 Ares64, which
share the same origin, so this is still one emulator family. This is not a faster run: nothing useful is done with the overrun yet.

## Movie
`runs/trigger_natural.json`. Polls 0 to 219 are our menu route (selects headset). Then the public US 1 Key resync by rcombs
(TASVideos user file 37135408704300908), then a changed tail from movie poll 2405, found by `search/moat_left.py` seed 105.
The unchanged public movie itself plays from power-on to the credits here (`runs/baseline_us1key_1.txt`, see `INDEX.md`).

## What happens (movie poll numbers, `runs/trigger105_*.txt`)
| Poll | Video frame | Event |
|---|---|---|
| 2403 | 5341 (approx.) | Mario leaves the moat area at speed -2,945,292; camera fixed in the real map (R held) |
| 2425 | 5386 | He moves from (920310, -76, -63229) to (723200, 2944, -593507) and jumps. The camera axis lags, so his camera-space position is (-111492, 2072, -929631) for one frame. His voice plays. |
| 2425-2426 | 5386-5387 | 15 updates on 2 notes get pan -0.338 (index -3, headsetPanRight 0x3f7e, headsetPanLeft 0x3bd0) |
| 2426-2427 | 5387-5390 | The audio task loses its dispatch table. No-picture build: 26 reads with count 255, the first of length 0xff8, then 8 less each time down to 0xf30 |

5386 video frames is about 89.8 s from power-on, counted in this emulator at 60 per second.

## Controls
| Run | Bad note updates | RSP DMAs with a non-zero count |
|---|---|---|
| Headset, run a | 15 | 26 |
| Headset, run b | 15 | 26 |
| Stereo, same tail but the public movie's own menu | 16 | 0 |
| Stereo, skeptic's matched control: only menu polls 151-181 differ | 15 | 0 |
| Headset, unchanged public movie tail | 0 | 0 |

## Why the normal route does not trigger it
The fixed camera turns to face Mario, so his camera-space x is close to 0 even 2 million units away. It lags for a few
frames after he moves between two far points. The published inputs do this once (poll 2421) but to the right, x = +79490,
where `external.c:1187` keeps the pan in range. Only the left side is unbounded (`external.c:1200`).

## Traps found on the way
- **A freeze is not evidence of the overrun.** Letting go of R makes the camera follow Mario and the game thread dies in
  `mtxf_to_mtx+34` (cause 0x3c, FPCSR unimplemented operation). It happens in stereo too. It also ends the run above, at
  poll 2438, because the recorded tail stops there.
- The join must keep C-down and C-left held while Castle Grounds loads. Without it the starting camera mode differs and the
  movie desyncs when control begins.

## With real pictures the game does not survive
The 26 reads and the continued run belong to the build that draws nothing. In the build with real pictures there is one such read, then
writes to 0xfffdf0 and 0x680008 (above 4 MB, no effect), then an endless RSP loop, and the game stops at poll 2487 (movie 2428). BizHawk also
stops there (2486). **Any statement that the game survives a trigger must come from a real-picture build.**

## The mechanism differs from the forced tests
The notes have just started, so the A_INIT branch runs (`synthesis.c:1393-1397`): its clear of 0x3f7e bytes covers all of DMEM. The forced
tests in `rsp-derail-analysis.md` used running notes and the aResample overrun. The usual stray write to address 0 does not happen here: the
3 writes of the derailed task go to addresses already written earlier in the run.

## Not known yet
Whether the derailed RSP can be steered from this state, whether a console behaves the same, and how early this can happen.
