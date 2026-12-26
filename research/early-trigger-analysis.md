# Early trigger for the headset pan overrun (H-0002): movement analysis

US ROM only unless marked JP. Emulator: headless ares. Logic frames ("game frames", one controller poll) run at 30 fps, VIs at about 60.
PU = parallel universe, 65536 units. V = Mario's speed in units per game frame; an air or ground quarter step moves V/4.
"Research only" marks tests that wrote RAM.

## A. What triggers it

### Source (L1)
- Pan formula: `src/audio/external.c:1164-1204`. x is not clamped on the branch at line 1200, so pan falls below 0 for x < -66000.
- Banks MOVING, ACTION, VOICE, GENERAL, ENV, OBJ, AIR, GENERAL2, OBJ2 use the positional pan, at the start of a sound
  (external.c:1386-1523) and again on every game tick while it plays (1570-1705). The MENU bank always uses 0.5.
  So Mario's own steps, landings and voice qualify, and a sound that already plays gets the new pan when he moves.
- Threshold: the sound player mixes channel pan 127/128 with layer pan 1/128 (`chan_setpanmix 127` in `sound/sequences/00_sound_player.s`,
  `src/audio/effects.c:70-78`). With a layer pan of 0.5 a note needs x <= about **-79,822**, not -79,200, and |z| >= 22000.
  Sounds whose channel uses `chan_setpanmix 0` never qualify.
- Distance does not stop a sound: beyond 22000 the volume is still 0.1 to 0.2 of full (external.c:1209-1261). Distance only
  affects priority inside the same bank (1016-1039).
- `cameraToObject` is written before the culling test (`src/game/rendering_graph_node.c:826-835`), so it is refreshed for culled objects.
- Camera: the camera matrix is converted to fixed point (rendering_graph_node.c:310-334, `src/engine/math_util.c:564-591`), so the
  camera has to stay within about 32768 of the origin. That needs the Fixed camera with R held (`src/game/camera.c:3163-3185`).
  Fixed can only be chosen in a course: the camera option is part of `render_pause_course_options`
  (`src/game/ingame_menu.c:2631-2676`, `:2741`), and the castle menu is a different state (`:2978-3028`).
- With the Fixed camera only the position is frozen. The focus still moves 0.8 of the way to Mario each frame (camera.c:2940-2950), so the
  camera turns to face him and camera-space x returns to 0 within a few frames. **Distance alone never triggers it.** Mario has to move
  across the line of sight, to the left, while one of his sounds plays.

### How much sideways speed is needed (model, L1; checked against the emulator to within 4%)
`search/mov_pan_model.py`. Mario runs n frames, then k frames along a direction turned by the given angle.
| Turn | Lowest V for x <= -79,822 | Remark |
|---|---|---|
| 90 deg | 370k (n=4, k=2), 325k (n=20, k=3), 623k (n=1, k=1) | one diagonal PU per quarter step is V = 370,728 |
| 45 deg | 646k (n=4, k=2), 1148k (n=1, k=1) | |
| 22.5 deg | 1255k (n=4, k=2), 2251k (n=1, k=1) | 1842k for n=1, k=1 if he stands 8 frames in between |
| 11.25 deg | 2492k (n=4, k=2), 4479k (n=1, k=1) | largest turn on the ground in one frame |

Limit for any path: about 320k. If the focus speed is 0 for one frame, one diagonal PU is enough when the view yaw is 14.5 to 31.3 degrees
off an axis. `camera.c:493-553` sets the focus speed to 0 for some hits; nobody has shown that by input here (L0).

### Forced position tests (L2, research only)
Written: Mario's position; focus speed only where stated. By input: Fixed camera in the VCUtM pause menu, R held, walking, the jump.
Headset on. Every pan given to `note_set_vel_pan_reverb` was logged. Script `search/mov_force_vcutm.py`, logs `runs/mov_force_vcutm.log`
and `runs/mov_force_exit.log`.
| Place | Movement | Focus write | camera-space (x, z) | Lowest note pan | Result |
|---|---|---|---|---|---|
| VCUtM | none (control) | no | (-250, -1381) | 0.078 | normal |
| VCUtM | 1 diagonal PU, all 4 directions | no | (about -1000, about -93000) | 0.078 | no trigger |
| VCUtM | 1 diagonal PU (-1,-1) | speed 0 for one frame | (-86972, -32196) | **-0.154** | 8 bad notes, n0 and n5 hold R3f80, L3c50 |
| Moat, after the exit from VCUtM | 1 diagonal PU, all 4 directions | no | (about -100, about -92500) | 0.324 | no trigger |
| Moat | V = 370,728: 4 frames diagonal, 90 deg turn, 2 frames | no | (-82370, -1656021) | **-0.119** | 4 bad notes, n7 holds R3f80, L3c50 |
| Moat | same, turn to the other side | no | (79115, -1655830) | 0.332 | no trigger |
| VCUtM | same path | no | (-80736, -1655863) | 0.078 | formula gives -0.112, but no Mario sound was left playing |

- So a natural sound, with natural camera behaviour, does give notes a pan <= -0.1. Only Mario's position was forced.
- A single diagonal PU does not do it without the focus write. This answers the coordinator's "one diagonal PU" question with no.
- The game kept running with the Fixed camera held. With a camera that follows him it stopped (`runs/mov_force_vcutm_invalid1.log`). The
  cause of that stop is not confirmed; the fixed-point conversion is the likely one (L1).
- `runs/mov_force_vcutm_invalid1.log` is a failed run: the "flat floor" was the death floor, and Fixed was never selected. Do not cite it.
- Not checked in these tests: whether the RSP leaves its normal path.

## B. Building speed
- A long jump multiplies speed by 1.5, with an upper limit only for positive speed (`src/game/mario.c:863-873`). The landing accepts a new long
  jump with Z held (`src/game/mario_actions_moving.c:1847-1872`). At one A press per 2 game frames that is x1.5 per 2 frames. L1.
- A quarter step to a place without floor counts as a wall and sets a backwards long jump to speed 0
  (`src/game/mario_step.c:388-501`, `src/game/mario_actions_airborne.c:388-426`), unless Mario is at or below the floor height stored at the start of
  the frame, which needs a floor that rises. L1.
- **Static floors cannot reach parallel universe speed by long jumps alone, in any level (L1).** Level boundaries are +-8192, so a usable quarter
  step in the main map is at most 23,170 long, and x1.5 gives 34,755. The nearest parallel floor is at least 49,152 away.
  With the real floors the gap is wider (table below). Dynamic floors and other ways to gain speed are not covered.
- This fits the known route, where the speed is built on the rising VCUtM elevators.

## C. Usable speed and direction
`search/mov_solver.py`, output `runs/mov_solver.log`. Static floors, 128-unit grid grown by one cell, so limits are on the generous side.
| Area | Largest main map quarter step | Nearest parallel floor | Ratio | V that keeps floor on 4 steps, 1 PU straight / diagonal |
|---|---|---|---|---|
| castle_grounds 1 | 19,820 | 49,152 | 2.48 | 247k-278k / 352k-389k |
| castle_inside 1 | 14,036 | 53,426 | 3.81 | 253k-271k / 361k-380k |
| castle_inside 2 | 15,180 | 50,816 | 3.35 | 249k-274k / 361k-382k |
| castle_inside 3 | 12,628 | 53,120 | 4.21 | 252k-270k / 362k-377k |
| vcutm 1 | 17,412 | 52,352 | 3.01 | 250k-275k / 355k-385k |

Direction has to be within about 3.5 degrees of the PU axis (Castle Grounds), 2 degrees (castle rooms), 3 degrees (VCUtM).

## D. By input

### VCUtM trigger, input only from power-on (L3)
The audio overrun triggers in Vanish Cap Under the Moat, earlier than the known moat trigger, by changing the public US 1 Key movie
(rcombs' resync) from movie poll 2191 on. Our headset menu route is in front (polls shifted by 59). No RAM writes, no state loads in the
verification runs. Scripts: planner `search/mov_vc_solve.py`, farm `search/mov_vc_farm.py`, report `search/mov_vc_report.py`, replay
`search/mov_verify.py`. 21 distinct triggers in `runs/mov_vc_trigger_list.json` (each with its full input tail).

Idea: Mario long-jumps on the checkerboard elevator as in the movie, reaching PU speed. One extra long jump is aimed so that a quarter
step lands on a parallel image of the elevator (still solid: `surface_load.c:754-784` uses last frame's distance), an air kick (B, speed
kept) keeps him there a frame, then he leaves to one side. The focus lags, so on the frame he moves his camera-space x is far negative
while his jump/kick voice plays. Movies saved: `runs/mov_trig_early.json` (earliest), `runs/mov_trig_idx1.json` (pan index -1 only, game
keeps running), `runs/mov_trig_alive.json`.

Verified from power-on (`runs/mov_vrf_*_{headset,stereo}.txt`):
| Movie | Headset: bad notes / lowest pan / long RSP DMAs / first bad VI | Stereo, same inputs: bad / long DMAs |
|---|---|---|
| mov_trig_early | 35 / -4.505 / 28 / vi 5011 (about 84 s) | 56 / 0 long DMAs |
| mov_trig_idx1 | 18 / -0.164 / 28 / vi 5013, game keeps running | 18 / 0 long DMAs |

- Headset derails the RSP (28 long DMAs, length 0xff8 count 255, the H-0001 signature); stereo with identical inputs gives the same bad
  pans and no long DMA. So the long DMAs come from the headset path, not from the far position. Same evidence shape as the moat trigger.
- About 84 s (vi 5011), against about 90 s (vi 5386) for the moat trigger, and with the ending not yet done either way, this is not a
  faster run (no L4). It settles that the overrun is reachable in VCUtM too, and earlier.
- Pan index -1 (x between -79,200 and -92,400): 4 of the 21 give only that index; fewest 18 bad notes (`mov_trig_idx1`), and 11 of 21
  leave the game running 12 frames later. Index -1 triggers need V about 2.0 to 2.1 million (one PU per quarter step short of the x/z axis).
- The two far points per quarter step make much larger |x| easy, so most triggers overshoot into index -2 or lower and more often stop the
  game. The useful knob is the second-leg yaw `yaw2`; the earliest reach is set by the last-long-jump poll p and the speed from it.

### Castle Grounds (negative result)
The JP movie's sticks do not sync on US: Mario reaches the hill three game frames early and slides back, best backwards speed -66 (sliding,
not a long jump). Preset C-down zoom (`runs/mov_base_cd.json`, L4 for "camera flag 0x2 set by input") did not fix it. As B/C show, no static
Castle Grounds floor reaches PU speed by long jumps, so the trigger has to use the VCUtM elevator either way.
