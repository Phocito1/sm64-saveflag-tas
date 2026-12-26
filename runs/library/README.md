# Run library

Every run here starts at power-on with an empty save, uses controller input only and an unmodified US ROM (SHA-1 9bef1128717f958171a4afac3ed78ee2bb4e86ce).
A run counts if it is likely possible on real hardware, needs no outside help or earlier save, and reaches the end. Fighting Bowser is optional.
**No run has been tried on a console yet.** Time = last input, in video frames (VI) from power-on divided by 59.826.

Files are write-protected copies. Written by `scripts/library.py` from `entries.json`; do not edit by hand.

## Grade A
Reaches the end in cm, our sound model built from console measurements (research/S-16), and survives several timing shifts there or fills the gaps of a partner. **Best candidates we have for real hardware.** Not proven there.

| Run | Time | Last input VI | Way to the end | Works in | Fails in | Independent review |
|---|---|---|---|---|---|---|
| [direct_run_10](direct_run_10.json) | 1:27.4 | 5231 | hidden stage select, straight to The End. No Bowser, no credits. Debug text is drawn over the picture | cm at 10 of 15 evenly spread phases (search agent); skeptic's own sound unit: 7 of 11 crystal offsets, 8 MB: works, reaches The End (main session) | cm at 60, 100, 300, 366, 650 (stops) and 450 (no write); crystal offset -30, -20, +5 and +20. Normal ares sound timing misses (one play). BizHawk not tested | main session 3 of 3 (cm 0, 30, 1435) with its own player. Stereo control clean. Skeptic pending |
| [direct_run_12](direct_run_12.json) | 1:27.4 | 5231 | hidden stage select, straight to The End. No Bowser, no credits. Debug text is drawn over the picture | partner of direct_run_10 (other menu presses): cm at 11 of 15 evenly spread phases; skeptic's own sound unit: 6 of 11 crystal offsets. Together with direct_run_10: 14 of 15 and 8 of 11 | cm at 650, 733, 1200 and 1300; crystal offsets -30, -15, -5, +5 and +20. BizHawk not tested | main session's grid test only (verify/mine_grid.py) |
| [console_run_3](console_run_3.json) | 3:04.4 | 11030 | door skip, Bowser in the Sky, Bowser 3, credits | cm at 9 of 15 evenly spread phases, to the credits at 0, 733, 1099 and 8 more near 0; skeptic's own sound unit: 8 of 11 crystal offsets, 8 MB | cm at 60, 100, 200, 300, 366, 550, 650 and with a small cartridge delay (1:1); crystal offsets -20, +5, +20 ppm; con12, con28, ii, ii8, normal ares. BizHawk not tested | main session 5 of 5 with its own player. Skeptic: upheld in the changed research core (research/reviews/S-15-17-review.md). Stereo control clean |
| [console_run_4](console_run_4.json) | 3:04.4 | 11030 | door skip, Bowser in the Sky, Bowser 3, credits | partner of console_run_3: credits at cm 60 and with the small cartridge delay; hits at 30, 200, 550, 1099 and in ii8 | cm at 100, 366, 733; con12, con28, ii | Skeptic: upheld in the changed research core (research/reviews/S-15-17-review.md) |
| [console_run_5](console_run_5.json) | 3:04.4 | 11030 | door skip, Bowser in the Sky, Bowser 3, credits | partner of console_run_3: credits at cm 366 and in con12; hits at 0, 30, 100, 733, 1099 | cm at 1435; with the small cartridge delay; con28 | Skeptic: upheld in the changed research core (research/reviews/S-15-17-review.md) |
| [console_run_1](console_run_1.json) | 3:13.8 | 11596 | door skip, Bowser in the Sky, Bowser 3, credits | cm 0, 30, 366, 733, 1099, cmg, con12, con28, ii8 to the credits; hits at 15 and 1450 | cm at 1435, 100, 200; ii; two of five small timing changes. BizHawk not tested | Skeptic: upheld in the changed research core (research/reviews/S-15-17-review.md) |

## Grade B
Works only in a small part of the timings of cm, only in older settings, or is barely tested. Less likely on a console.

| Run | Time | Last input VI | Way to the end | Works in | Fails in | Independent review |
|---|---|---|---|---|---|---|
| [saveflag_rf3](saveflag_rf3.json) | 3:04.0 | 11010 | door skip, Bowser in the Sky, Bowser 3, credits | ii8 only (sound rounded down, which Accu64's console measurements contradict), also there with p=1 and s=1 | con12 and con28 (console-measured sound): freezes at the glitch. rr, ri, ir, ii. BizHawk not tested | upheld for ii8 only; reviewer: fails when lengths are rounded up |
| [console_run_2](console_run_2.json) | 3:04.7 | 11048 | door skip, Bowser in the Sky, Bowser 3, credits | cm 0 and 1099 to the credits; hits at 15 and 30. Older form of console_run_3 | two small timing changes (1:1, 2:1). Few settings tested | pending |
| [saveflag_rf4](saveflag_rf4.json) | 3:13.8 | 11594 | door skip, Bowser in the Sky, Bowser 3, credits | con12 (11596), ii8, ii, ir, rr | cm at its centre and 5 of 9 phases near it (works at 4), 366, 733, 1099, con28, ri | upheld, 2 of 2 in four settings and with lengths rounded up |
| [saveflag_ac2](saveflag_ac2.json) | 3:14.0 | 11608 | door skip, Bowser in the Sky, Bowser 3, credits | con28 (11608), rr, ri, ir, ii | cm at all 9 phases near the centre and 1099 (works at 366 and 733), con12, ii8, BizHawk | upheld, 8 of 8 in the old settings. con28 not reviewed |

## Grade C
Only finishes in the fast setting (rr). Not viable as it is. Kept as a target.

| Run | Time | Last input VI | Way to the end | Works in | Fails in | Independent review |
|---|---|---|---|---|---|---|
| [stagesel_direct_1](stagesel_direct_1.json) | 1:26.8 | 5190 | hidden stage select, straight to The End. No Bowser | rr, also with exact sound lengths there | con12, con28, ri, ir, ii, ii8 | upheld for rr only |
| [stagesel_run_1](stagesel_run_1.json) | 2:04.6 | 7453 | hidden stage select, Bowser 3, Grand Star, then back to the menu. Does not reach The End | rr, also with exact sound lengths there | ri, ir, ii, ii8 | upheld for rr only |
| [stagesel_run_1_theend](stagesel_run_1_theend.json) | 2:30.4 | 8995 | hidden stage select, Bowser 3, menu again, The End | rr, also with exact sound lengths there | same glitch input as stagesel_run_1 | upheld for rr only |
| [saveflag_v3](saveflag_v3.json) | 3:04.2 | 11018 | door skip, Bowser in the Sky, Bowser 3, credits | rr | rr with exact sound lengths, interpreters, BizHawk | upheld for rr only |

## Proof and hashes
| Run | SHA-1 | Source | Proof | Research |
|---|---|---|---|---|
| direct_run_10 | `ec9db967adc0e0b323c8642597ef1b751098a194` | `runs/direct_run_10.json` | `runs/final/direct/p0.txt`, `runs/final/direct/p30.txt`, `runs/final/direct/p1435.txt`, `runs/final/direct/stereo.txt`, `runs/final/direct/p0.png` | S-18 |
| direct_run_12 | `758b809ab561145df81630c411d326e4ec2168b3` | `runs/direct_run_12.json` | `runs/final/direct/grid/d10_h3_36.cm_0.txt`, `runs/final/direct/grid/d10_h3_36.cm_366.txt`, `runs/final/direct/grid/d10_h3_36.cv_0.txt` | S-18 |
| console_run_3 | `5d2fbe3704c878ff159633e2cacc50eba53ce400` | `runs/console_run_3.json` | `runs/final/cm/console_run_3.0a.txt`, `runs/final/cm/console_run_3.0b.txt`, `runs/final/cm/console_run_3.30a.txt`, `runs/final/cm/console_run_3.1435a.txt`, `runs/final/cm/console_run_3.733a.txt`, `runs/final/cm/console_run_3_stereo.0a.txt` | S-17 |
| console_run_4 | `aefd3d39606af7f098dcf2efeffbbdd7adb00366` | `runs/console_run_4.json` | `runs/cs/full/fast2p.cm_60.txt`, `runs/cs/full/fast2p.cm_0_11.txt` | S-17 |
| console_run_5 | `e3ed7d02886d2f33bd8a0290e1320cfac6598e54` | `runs/console_run_5.json` | `runs/cs/full/fast2q.cm_366.txt`, `runs/cs/full/fast2q.con12.txt` | S-17 |
| console_run_1 | `75895f2fec49e1eaf3fbde61b441818f538accc7` | `runs/console_run_1.json` | `runs/cs/full/cand1.cm_0.txt`, `runs/cs/full/cand1.cm_30.txt`, `runs/cs/full/cand1.cm_366.txt`, `runs/cs/full/cand1.con28_0.txt`, `runs/cs/full/cand1st.cm_0.txt` | S-17 |
| saveflag_rf3 | `f61a43635785c6824b7831afba6139dcb48f4692` | `runs/saveflag_run_rf_3.json` | `runs/final/rf3_mine.txt`, `runs/rf/po/saveflag_run_rf_3.ii8.json`, `runs/rf/po/saveflag_run_rf_3.ii8_p1.json`, `runs/rf/po/saveflag_run_rf_3.ii8_s1.json`, `runs/snd/saveflag_rf3_ii12.txt`, `runs/snd/saveflag_rf3_ii28.txt` | S-12 |
| console_run_2 | `3f75ea12654c674b35880e1e70b5f737c2041be7` | `runs/console_run_2.json` | `runs/cs/full/fast1.cm_0.txt`, `runs/cs/full/fast1.cm_1099.txt` | S-17 |
| saveflag_rf4 | `b64badd92ecec093f75bbad273ed63438a39d043` | `runs/saveflag_run_rf_4.json` | `runs/final/rf4_mine_rr.txt`, `runs/rf/po/saveflag_run_rf_4.ii8.json`, `runs/rf/po/saveflag_run_rf_4.ii.json`, `runs/rf/po/saveflag_run_rf_4.rr.json`, `runs/snd/saveflag_rf4_ii12.txt`, `runs/snd/saveflag_rf4_ii28.txt` | S-12 |
| saveflag_ac2 | `d0e682e0d04a782e4686e48c6d056bb4f0849392` | `runs/final/saveflag_run_ac2_checked.json` | `runs/final/ac2_mine.txt`, `runs/snd/saveflag_ac2_ii28.txt`, `runs/snd/saveflag_ac2_ii12.txt` | S-09 |
| stagesel_direct_1 | `f8d1b1e21e5149674b8cf8e266e84e2fa2c8e375` | `runs/stagesel_direct_1.json` | `runs/final/ssd1_mine.txt`, `runs/final/ssd1_end_plus300.png`, `runs/ss/direct1.stereo.json`, `runs/snd/stagesel_direct_1_ii12.txt`, `runs/snd/stagesel_direct_1_ii28.txt` | S-11 |
| stagesel_run_1 | `2e7329e92122d932bb7c5c9ecdaae075f2c95020` | `runs/stagesel_run_1.json` | `runs/final/ss1_mine.txt`, `runs/ss/run1.ri.json`, `runs/ss/run1.ii.json`, `runs/ss/run1.ii8.json` | S-11 |
| stagesel_run_1_theend | `19d4bef9b77d35239d517a8bf494f2eb66fe2d99` | `runs/stagesel_run_1_theend.json` | `runs/final/ss1e_mine.txt`, `runs/final/ss1e_end_plus300.png`, `runs/ss/theend1.stereo.json` | S-11 |
| saveflag_v3 | `ddd344c3ed46ca7da45e4b155d89ae3952392bce` | `runs/final/saveflag_run_v3_checked.json` | `runs/final/v3_mine.txt`, `runs/final/v3_stereo.txt` | S-04 |

Settings: rr = both recompilers, ii = both interpreters, ri and ir = mixed, ii8 = ii with sound lengths in steps of 8 bytes (research build).
