# Baseline: the published 1 Key TAS, split into segments

Written 2026-12-25. Movie: TASVideos 7161S / publication 4490M, **JP** ROM (SHA-1 in `external/movies/7161S/bk2/Header.txt`).
We have the US ROM only, so nothing here was replayed. The table comes from the input file, not from watching the game.

## Totals, by timing method
| Time | Method | Source |
|---|---|---|
| **4:18.983** | TASVideos timing: power-on to last input, 15539 BizHawk video frames at 60 fps | [7161S](https://tasvideos.org/7161S), frame count checked with `scripts/base_segments.py` |
| about 4:16.4 | Same run as the original Mupen `.m64`. About 15384 VIs by a forum post | [4490M](https://tasvideos.org/4490M), [topic 22711](https://tasvideos.org/Forum/Topics/22711) |
| 4:15.78 | Console time given by the authors. Exact start and end points are not defined there | [7161S](https://tasvideos.org/7161S) |
| none found | Ultimate Star Spreadsheet console time | No source read here says that 4:15.78 follows that sheet's rules |

- The same movie is 4:18.98, 4:16.4 or 4:15.78 depending on method. A new run must be compared by the same one.
- The submission text also contains 4:21.67 and 4:22.60. Those belong to the **2016** run (text copied from 5237S).
- A US version of the 2016 run exists: rcombs, 15678 frames, 4:21.300 Mupen, 4:24.32 on console
  ([user file](https://tasvideos.org/UserFiles/Info/37135408704300908)).

## How the boundaries were set
Frames are video frames counted from 0 in the bk2. All boundaries fall on an input change (script check: 0 exceptions).
What happens on each side is my reading of the input pattern, so every boundary has a mark:
- **M** read from the movie: the pattern has one clear meaning (A/B mashing = text, Start then stick down + A = exit course, Z + A
  tapping = BLJ, rotating stick = Bowser swing), and the order matches the known route.
- **S** also stated in the submission text (that the event exists; the submission gives no frame numbers).
- **E** estimated: the input changes here, but the exact event (loading zone, landing, fade) can be some frames away.

Kinds: play = Mario is controlled. text = dialog. menu = file select, pause, save. fixed = nothing useful can be pressed.

## Segment table (seconds = frames / 60, TASVideos timing)
| # | Frames | Length | Sec | Kind | What happens | Mark |
|---|---|---|---|---|---|---|
| 1 | 0-510 | 511 | 8.52 | fixed | Power-on, logo, title. First Start at 511 | M |
| 2 | 511-740 | 230 | 3.83 | menu | Title exit, file select, level load starts. First A at 547 | E end |
| 3 | 741-3428 | 2688 | 44.80 | fixed | Peach's letter, flight, pipe. No input at all from 1145 to 3428 | E start, M end |
| 4 | 3429-3492 | 64 | 1.07 | text | Lakitu's text (`camera.c:9592`, DIALOG_033) | M |
| 5 | 3493-3856 | 364 | 6.07 | play | Castle Grounds: pipe to sandbar, BLJ from about 3781 with pause presses, jump into the water | M start, S, E end |
| 6 | 3857-3982 | 126 | 2.10 | fixed | Drop into Vanish Cap Under the Moat (VCUtM), load | E |
| 7 | 3983-4068 | 86 | 1.43 | text | VCUtM welcome text (`levels/vcutm/script.c:66`, DIALOG_129) | M |
| 8 | 4069-4450 | 382 | 6.37 | play | Run to the elevator | M start, E end |
| 9 | 4451-4522 | 72 | 1.20 | menu | Camera turned, Start at 4491, fixed camera chosen, unpause | M, S |
| 10 | 4523-4766 | 244 | 4.07 | play | Elevator BLJ (taps 4573-4694), then the void out | M, S, E end |
| 11 | 4767-6016 | 1250 | 20.83 | play | Back in the moat, swim, parallel universe route, moat door. Not split further: the input does not show which part is which. Contains 5125-5246 with no input | S, E |
| 12 | 6017-6124 | 108 | 1.80 | fixed | Moat door and basement load, no input | M length, E meaning |
| 13 | 6125-6426 | 302 | 5.03 | play | Basement, SBLJ from the wooden door (6291-6334), DDD skip | M, S |
| 14 | 6427-6540 | 114 | 1.90 | fixed | Load Bowser in the Fire Sea (BitFS) | E start, M end |
| 15 | 6541-7518 | 978 | 16.30 | play | BitFS, opened with a slide kick (6545) | M, S, E end |
| 16 | 7519-7932 | 414 | 6.90 | fixed | Pipe, load Bowser 2 | E start, M end |
| 17 | 7933-7976 | 44 | 0.73 | text | Bowser 2 opening text | M |
| 18 | 7977-8948 | 972 | 16.20 | play | Bowser 2: BLJ, grab at 8477, swing, throw at 8573, hit | M, S |
| 19 | 8949-9034 | 86 | 1.43 | text | Bowser 2 closing text | M |
| 20 | 9035-9690 | 656 | 10.93 | play | Key falls, camera kept off lag sources, key grabbed. Mostly waiting | S, E end |
| 21 | 9691-10054 | 364 | 6.07 | fixed | Key cutscene and exit, no input | M length |
| 22 | 10055-10074 | 20 | 0.33 | menu | Save menu, down twice and A | M |
| 23 | 10075-10164 | 90 | 1.50 | play | Basement, slide kick into the Dire, Dire Docks (DDD) painting | M, S |
| 24 | 10165-10376 | 212 | 3.53 | fixed | Load, star select (A at 10375) | M |
| 25 | 10377-10593 | 217 | 3.62 | fixed | DDD loads, Mario cam presses, wait until pause is allowed | M, S |
| 26 | 10594-10599 | 6 | 0.10 | menu | Pause, exit course | M |
| 27 | 10600-10665 | 66 | 1.10 | fixed | Load lobby | M |
| 28 | 10666-10810 | 145 | 2.42 | play | Lobby to the upstairs key door | M |
| 29 | 10811-11263 | 453 | 7.55 | fixed | Key door cutscene and second floor load, no input | M length |
| 30 | 11264-11515 | 252 | 4.20 | play | Spiral stairs, SBLJ (11410-11447), wall hug, to the 50 star door | M, S |
| 31 | 11516-11579 | 64 | 1.07 | text | 50 star door text, used to store speed | M, S |
| 32 | 11580-11849 | 270 | 4.50 | play | Clock punch, stairs, Bowser in the Sky (BitS) entry | S, E end |
| 33 | 11850-11964 | 115 | 1.92 | fixed | Load BitS | E start, M end |
| 34 | 11965-13356 | 1392 | 23.20 | play | BitS with the squish cancel jump. The submission says Mario waits for the rotating axle before it | M start, S, E end |
| 35 | 13357-13664 | 308 | 5.13 | fixed | Pipe, load Bowser 3, no input | M |
| 36 | 13665-13746 | 82 | 1.37 | text | Bowser 3 opening text | M |
| 37 | 13747-14966 | 1220 | 20.33 | play | Bowser 3, three swings, throws at about 13987, 14273, 14565 | M |
| 38 | 14967-15304 | 338 | 5.63 | text | Last hit to end of the closing text, A/B mashed from 14983 | M |
| 39 | 15305-15538 | 234 | 3.90 | fixed | Grand Star appears, last input (Z + A) at 15537 | M |

### Split (TASVideos timing)
| Kind | Frames | Seconds |
|---|---|---|
| play | 8517 | 141.95 |
| fixed | 5930 | 98.83 |
| text | 764 | 12.73 |
| menu | 328 | 5.47 |
| all | 15539 | 258.98 |

- Everything not "play": 117.03 s. "Fixed" does not mean "cannot be removed": a route change can skip the whole segment.
- The split between play and fixed is good to about 1 s per E boundary, not to the frame.
- Reproduce: `external/venv/Scripts/python.exe scripts/base_segments.py "external/movies/7161S/bk2/Input Log.txt"`

## What this means for a US run
- First control is at video frame 3493 here (JP) and 3662 in our unoptimised US test (INDEX.md): 169 frames, 2.8 s. The JP movie
  is optimised and the emulators differ, so this is not the true version difference. See `prior-art.md` (c).
- When a code execution trigger is available, frame counts from the table give its best case. A credits warp right after:
  first control (3493) = 58.2 s, VCUtM entry (about 3983) = 66.4 s, first parallel universe speed (about 4695) = 78.3 s, JP, TASVideos
  timing. Add the headset menu detour (about 2 s in our test) and the time from trigger to the last needed input.

## Largest pieces, in order, and what would have to be true
1. **Intro, 45.9 s (3 to 4).** `level_update.c:1181-1192` skips it only if a demo is running, the debug level select is on, or the
   save file already exists. So a file flag would have to be set by input before the first level load. Two ways were read and ruled out in
   source: the title clears the demo pointer (`title_screen.c:49`), and starting a file clears a leftover warp (`level_update.c:1254`).
2. **Bowser 3 with its texts and the star, 31.2 s (36 to 39).** Fewer than three hits, or a way to start the ending without the
   Grand Star. The ending itself needs only a warp to node 0xF8 (`level_update.c:616`, `:851-855`).
3. **BitFS and Bowser 2 as a block, 60.5 s (14 to 22), plus DDD exit 9.9 s (23 to 27).** The upstairs door would have to open, or the
   second floor load, without the second key. The community says no way is known (`prior-art.md`).
4. **BitS, 23.2 s (34).** A faster height gain than the squish cancel, or a cycle wait removed.
5. **Moat return and door, 20.8 s (11).** A route from the void out to the door with less swimming, or enough speed for
   parallel universes without visiting VCUtM.
6. **BitFS alone, 16.3 s (15)** and **Bowser 2 alone, 16.2 s (18).** Movement gains only; found gains are in frames, not seconds.
7. **Key fall and grab, 10.9 s (20).** The key would have to land sooner or be touchable in the air.
8. **Logo and title, 8.5 s (1).** Start accepted earlier. No idea known.
9. **Key door cutscene, 7.6 s (29).** Another trigger for the second floor load.
10. **All other loads and fades.** Only a route with fewer warps changes them.

Movement polish is worth about 2 s in total so far (see `prior-art.md` c). Only a route break or code execution removes whole segments.
