---
id: S-12
title: A fast run with audio lengths in steps of 8 (ii8), and one file that finishes in four of five settings
level: L4 (full input files from power-on, unmodified US ROM, one emulator, input only). Fast file in ii8 only, slower file in ii8, ii, ir and rr
version: us
status: open. Two full runs work. No file is both fast and works in several settings, and none finishes in ri. Reviewed by a skeptic (2026-12-26) - all four files stand at L4, but ii8 is one of several readings of the 8-byte rule, and rf_3 needs lengths rounded down as ii8 does
time_saved_estimate: 8 video frames at the last input against v3 (11010 in ii8 against 11018 in rr). The gain is mostly reach, not speed
---
# S-12 Robust and fast

2026-12-26. US ROM only. Headless ares v148, 4 MB, empty EEPROM. VI = video frame from power-on (about 60 per second). Poll = controller read (30 per second).
Scripts `scripts/rf_*`, data `runs/rf/`. No web search.

**Settings:** rr = CPU and RSP recompiler (setting of v3). ii = both interpreters. ri = CPU recompiler with RSP interpreter. ir = the opposite.
**ii8** = ii, and the audio length register counts in steps of 8 bytes (knob a:2 of `external/n64headless_xr`). It is our best model of a console, but it is still a model.

## Answer
1. **`runs/saveflag_run_rf_3.json` finishes in ii8 with the short route: last input VI 11010, Grand Star 11016.** 2 of 2 replays equal, stereo control clean. It has 42 stars, the door bit, key 2 and the drained moat.
   v3 has 11018 / 11024, but only in rr. In ii8 v3 and ac_2 (S-09) reach no Grand Star, and the published movie needs 15858 / 15864, so rf_3 is 4848 VI (about 81 s) faster there.
2. **`runs/saveflag_run_rf_4.json` is one file that finishes in rr, ir, ii and ii8** (2 of 2 each, stereo control clean in each). It has 64 stars and needs the long route: last input VI 11593 to 11596.
3. **ri is the gap.** rf_4 derails there too, but its list ends 8 bytes later and nothing is written.
4. **Fast and robust together was not found.** The picture behind rf_3 hits only with one list end and with RSP states that I saw in ii8, not in ii or rr.
5. **Fast pictures are rare, but not too rare:** 2 independent groups in about 371,000 drawn pictures (about 97,000 of them repeats).
6. **Best lead:** the group ef9bb79a writes fast flags with **all 80** RSP states I recorded over the settings, if the list ends at 0x1D1C18. I could not reach that end with its camera.

## Claim
Input alone can make a hit that works in ii8 and allows the route of v3.
**Disproved if** no picture with fast flags exists for the RSP states and list ends reachable in ii8, or if hits found from states fail from power-on. Neither happened.
**Budget** 5 hours, 11 emulators. Used about 4.5 hours.

"Fast flags" = door bit 0x80 or key 2 (0x20), and moat drained (0x200), and fewer than 50 stars.

## Prior art
`S-01-fast-hit.md` (pictures, offline model, route of fast_4), `S-02-route-speed.md`, `S-03-robustness.md`, `S-07-exit.md`, `S-08-exit-hit.md`, `S-09-accurate-setting.md` (ac_2 works in rr, ii, ri and ir, but not in ii8).

## 1. Full runs
All from power-on in a fresh process with `verify/xr_play.py`, where memory writes, save states and hooks are blocked. Last input / Grand Star in VI. Logs `runs/rf/po/<name>.<setting>.json`.

| File | Flags | ii8 | ii | ir | rr | ri |
|---|---|---|---|---|---|---|
| `saveflag_run_rf_1.json` | 4a17278e, 64 stars | 11594 / 11600, 2 of 2 | hit fails | hit fails | hit fails | hit fails |
| `saveflag_run_rf_2.json` | ff8c4e60, 43 stars, key 2 | 11306 / 11312, 2 of 2 | hit fails | hit fails | hit fails | hit fails |
| **`saveflag_run_rf_3.json`** | 75cca6e4, 42 stars, door | **11010 / 11016, 2 of 2** | no write, game stops | no write, game stops | no write, game stops | no write, game stops |
| **`saveflag_run_rf_4.json`** | 4a17278e, 64 stars | **11594 / 11600, 2 of 2** | **11596 / 11602, 2 of 2** | **11596 / 11602, 2 of 2** | **11593 / 11599, 2 of 2** | no write, no Grand Star |
| v3 (for comparison) | 80deb6b2 in rr | no write, game stops | S-09 | S-09 | 11018 / 11024 (INDEX) | S-09 |
| `saveflag_run_ac_2.json` (S-09) | 4a17278e in rr | junk flags (8037e20c), game stops | S-09 | S-09 | 11605 / 11611 (S-09) | S-09 |
| Published US movie | no glitch | 15858 / 15864, 1 of 1 | S-09 | not run | 15852 / 15858 (S-04) | not run |

- "Hit fails" was tested with the bare hit from power-on (h121_0, h431_0), not with the full file. rf_3 and rf_4 were played as full files, 1 of 1 where they fail.
- All files listed with a time reach the credits.
- **Stereo control** (menu set to stereo, same length): no derail, flags 0, no Grand Star. rf_1, rf_2 and rf_3 in ii8, rf_4 in ii8, ii, ir and rr (`rf_*_st.*.json`).
- rf_4 replaces rf_1. rf_2 is replaced by rf_3: unlocking the door with key 2 costs 186 polls.
- The routes behind the landing are old: `runs/saveflag_run_fast_4.json` for rf_1 and rf_4, v3 for rf_2 and rf_3.
- SHA-1: rf_3 F61A43635785C6824B7831AFBA6139DCB48F4692, rf_4 B64BADD92ECEC093F75BBAD273ED63438A39D043.

## 2. Timing knobs
p and s add clocks per PI and RSP DMA, a is the audio length register, j the CPU/RSP interleave. One replay each, bare hit from power-on, watched 5000 VI.

| Knob | Hit of rf_3 in ii8 | Hit of rf_4 |
|---|---|---|
| p:1 | writes, alive | writes, alive in rr, ii and ii8 |
| p:8 | writes, alive | not run to the end |
| s:1 | writes, alive | ii8: writes, alive. **rr: no write, game stops** (other audio buffer) |
| s:8 | writes, alive | not run to the end |
| s:3 with p:3 | writes, alive | not run |
| j:4000, j:2048 | writes, alive | not run |
| a:3 instead of a:2 | **no write**, game goes on (other audio buffer) | not run |
| a:2 in rr | no write | writes, alive |
| a:2 in ri | no write, game stops | no write, game goes on |
| a:2 in ir | no write, game goes on (other audio buffer) | **no write, game stops** (other audio buffer) |

- **The full rf_3 file** also finishes in ii8 with p:1 (11012 / 11018) and s:1 (11010 / 11016), 1 of 1 each.
- These knobs do act: up to poll 400 the audio buffer sizes differ in 189 (s:1), 622 (p:1) and 267 (s:8) of about 1,175 frames. **j:4000 changes nothing** there, so passing it is no evidence (`runs/rf/knob_*.json`, `scripts/rf_knob.py`). j:2048 was not checked this way.
- So rf_3 stands small timing changes, but not another audio length rule or a recompiler. v3 loses its write with one extra clock per DMA (S-09, review).
- rf_4 is less solid than its four settings suggest: s:1 breaks it in rr and a:2 breaks it in ir. In ii8 it stands p:1 and s:1. Logs `runs/rf/po/h431_1.list.*`, `h702_0.list.*`.

## 3. How the hits were found
States and an offline model were used for the search only (L2). The files themselves are input only.
- **New menu head (2.6).** Of 375 menu variants, 11 give the same audio buffer in all five settings. 2.6 is one of them and about 12 VI faster than the old one. With the old head ii8 derails in the other buffer, where the known pictures do not fit.
- **Pictures** depend on the camera one poll before the first R press, not on Mario's plan (11 of 12 exact). **Sounds** depend on the C presses and on when he slows down.
- **Drawing.** `rf_draw.py` draws the picture for random camera walks and tests it with the RSP states of ii8. Real input gives the same picture for the groups found.
- **The C-up trick.** The camera of the fast picture 27757a03 contains an early C-down, so it is zoomed out and later C-downs sound different. Without a fix about 6,000 sounds gave 0 hits.
  A C-up while R holds the camera undoes the zoom and leaves the picture alone. Then 14,445 sounds gave 10 hits, 8 of them alive (`runs/rf/steer.43?.log`), and 5 of the 8 have fast flags.
- Interpreter states continue like power-on. **States of ri do not:** for the hit of rf_4 the state gave list end 0x1D1E38, power-on 0x1D1E18.

| Step | Count | Log |
|---|---|---|
| Stored pictures of S-01 with ii8 states | 19,203 pictures, 7 with any key, 0 fast | `scan2.ii8.log` |
| Drawn pictures | about 371,000 with repeats, 2 fast groups | `draw.*.log` |
| Fast hits from power-on in ii8 | 2 of 2 tested (h431_0, h431_1) | `po/` |
| 64-star pictures in ii8, seeds 601 to 606 | 47 predicted hits played, 24 alive with 4a17278e | `hits.60?.jsonl` |
| of these 24, also a write in ii | 3 | `dual.ii.jsonl` |
| of these 3, also a write in rr | 1 (rf_4) | `dual.rr.jsonl` |

## 4. Why one file for all settings is hard
- The settings play the same input with slightly different buffer sizes, so the list ends 8 to 40 bytes apart. ii and ir agree in 55 of 57 stored inputs, but ii8 agrees with any other setting in only 6 or 7 of 57, and all five never did (`agree.2.6.*`).
- Pictures that hit at two list ends would help. Among about 3,500 drawings near the 64-star pictures there was none (`multi.50?.log`).
- Neighbours of the rf_4 hit (about 1,400 sounds in rr) gave nothing new. All 22 that work in four settings are the same sound with a C-up that does nothing. 9 of these C-up variants in ri end at 0x1D1E18 again, and a tenth does not derail.
- **The fast picture of rf_3 is tied to ii8.** For its 8 hits, neither the RSP state in ii nor the one in rr can write a key at any list end (`states.ii.log`, `states.rr.log`).
- **ef9bb79a is not tied.** All 9 pictures of the group write fast flags with all 80 recorded states at 0x1D1C18 (offline model, `scripts/rf_allstates.py`, `allstates.log`). In 2,151 sounds in ii8 the lowest end was 0x1D1DA0.
  Only one late pattern (C-down at tail polls 55 and 58) ever reached 0x1D1C08 to 0x1D1C48, and only with cameras that are not zoomed out. This group is zoomed out. With the C-up trick it does not derail in ii8 (441 of 441 sounds).
- Without the C-up, 273 sounds in rr and 63 in ii went no lower than 0x1D1DB0 and 0x1D1DD8 (`steer.45?.log`). That is a small sample.

## Mistakes and dead ends
- An early filter dropped rare list ends, so the near search never tested 0x1D1C18. Fixed; it cost some of the drawing.
- The fast drawing function read the wrong buffer for two of the four plan kinds. The group 7f34d0aa it reported is not real.
- The picture b8ef2c8e of S-01 can hit in ii8 only with a state seen in 0.18 % of the cases. Given up.
- Processes repeated the same cases until they shared one log.
- I first screened neighbours with ri states, which are not reliable (above).

## Limits
- One emulator (ares v148). BizHawk and a real console were not tested. **ii8 is a model, so none of this shows what a console does.**
- 11010 in ii8 and 11018 in rr are different settings. Compare within one setting where possible.
- ~~No `skeptic` review: this track cannot start that agent.~~ Reviewed, see the end of this page.
- The offline model predicts whether something is written, but its flag values are often wrong. All flags above are from real play.
- At most 11 emulator processes by my count, but short tests may have touched 12 for moments.

## Next experiment
1. Reach list end 0x1D1C18 with a picture like ef9bb79a from a camera that is **not zoomed out** (no early C-down). Draw only such cameras with the first R poll at 2222 and test them at 0x1D1C08 to 0x1D1C48. There every setting could write fast flags.
2. More hits like rf_4 until one also works in ri (I would guess 1 in 10), testing ri from power-on only.
3. Put the exit of S-07 (133 VI faster) under a fast hit. It needs new pictures.
4. Have the skeptic replay rf_3 and rf_4, then try a second core and a console.

## Review (skeptic, 2026-12-26, 10 AM)
Own player `verify/yr_play.py` (bare library calls: start, setting, knobs, frame, input list, reads; no state, write or hook function is ever looked up). Every run is a fresh process from power-on with real pictures, blank EEPROM and the ROM hash checked.
Logs `runs/yr_review/s12_*.json`, one line per run with `verify/yr_sum.py`. Times are last input / Grand Star in video frames (VI) from power-on, about 60 per second.

**Verdict: stands, L4 in one emulator. But ii8 is not "exact", and rf_3 needs lengths that are rounded down as ii8 does. rf_4 is the sturdier file.**

| File | ii8 | ii | ir | rr | ri |
|---|---|---|---|---|---|
| rf_3 | **11010 / 11016**, 2 of 2 | no write, stops | no write, stops | no write, stops | no write, stops |
| rf_4 | **11594 / 11600**, 2 of 2 | **11596 / 11602**, 2 of 2 | **11596 / 11602**, 2 of 2 | **11593 / 11599**, 2 of 2 | no write, goes on |
| rf_2 | 11306 / 11312, 2 of 2 | | | | |
| rf_1 | 11594 / 11600, 2 of 2 | | | | |
| v3 | no write, stops | | | 11018 / 11024 | |
| ac_2 | junk flags 8037e20c, stops | | | 11605 / 11611 (S-09 review) | |
| Published US movie | 15858 / 15864, 1 of 1 (no glitch, no headset menu) | | | | |

- The two replays of each file have equal writes, list ends and game state in every video frame. For ii, ir and rr one replay used the normal core and one the research core at rest, so the research core is not the cause and the settings are not mixed up.
- Stereo controls: rf_1, rf_2, rf_3 in ii8 and rf_4 in ii8, ii, ir and rr. No derail, flags 0, no Grand Star, watched 5000 VI after the last input. They differ from the runs in 22 menu polls only.
- Full files with a knob in ii8: rf_3 p=1 11012 / 11018, s=1 11010 / 11016 (as claimed). New: **rf_4** p=1 11596 / 11602, s=1 11594 / 11600.
- rf_4 in rr with s=1 and in ir with a=2: no write, stops. In rr with a=2: writes. All as claimed.
- Recount of the logs: 371,214 drawn pictures with 97,056 repeats, 10 fast-picture hits with 8 alive and 5 fast, 47 played, 24 alive, 3 also in ii, 1 also in rr. All hold.

**Does ii8 model what it says?** Partly.
- Yes: none of 5,206 length reads up to VI 5300 is off a multiple of 8, in plain ii about half are. The knob changes reads only, not the clock or the DMA.
- **It is not an exact length.** Like plain ii it sometimes returns a value one step old: the first case is read 252, 264 instead of 256 (plain ii: read 77, 400 instead of 396; `verify/yr_exact.py`). With exact lengths in steps of 8 (a=3) **both rf_3 and rf_4 lose the write**. rf_4 also loses it in ii and rr with a=1.
- **"Steps of 8" can be read in more than one way.** ii8 rounds down. I built a private research core with the other readings (`verify/yr_ares`, `external/n64headless_yr`):

| Reading of the rule | rf_3 | rf_4 |
|---|---|---|
| round down (ii8) | works | works |
| round down, next buffer shown at once at the end of a buffer (a=16) | writes, alive | writes, alive |
| **round up** (the word is counted off after both samples have played, a=4) | **no write, stops** | **full run 11596 / 11602, 2 of 2** |
| round down and one word fetched ahead (a=8) | no write, stops | no write, stops |
| round down, never old (a=3) | no write, goes on | no write, stops |

  Rows without a time are one replay up to VI 5300. rf_1 and rf_2 also lose the write with rounding up. Nobody here knows which reading a console follows (L1 at best).
- So "rf_4 is less solid than its four settings suggest" is true, but rf_3 is less solid still. **For a console I would try rf_4 first, although it is 584 VI slower than rf_3 in ii8.**

**The 8 VI against v3** compare ii8 with rr. There is no setting in which both files finish, so it is not a measured gain over v3.

**Not checked:** the offline model (group ef9bb79a, 80 states; its log says what the page says), the picture drawing, the knobs s=8, p=8, j. No second emulator and no console.
