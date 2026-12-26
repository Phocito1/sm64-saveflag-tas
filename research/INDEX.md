# Research index

Updated 2026-12-26, evening. ROM: US only (SHA-1 9bef1128717f958171a4afac3ed78ee2bb4e86ce).
Evidence levels are defined in `CLAUDE.md`. Plain summary: [SUMMARY.md](SUMMARY.md). Runs and grades: [runs/library](../runs/library/README.md).

## Read this first (newest)
- **Fastest: `runs/direct_run_10.json`, no Bowser, "The End" at last input VI 5231 (1:27.4).** L4 in the research build cm: debug byte 0x8032D58C written by input at VI 5009. 10 of 15 evenly spread phases (search agent), 3 of 3 (0, 30, 1435) in the main session's own player (`runs/final/direct/`), 7 of 11 crystal offsets in the skeptic's build (misses -30, -20, +5 and +20), 8 MB works, stereo control clean. Traced: `runs/glitch/dr10_*`, `scripts/glitch_show_direct.py`. [S-18](S-18-solve-mute-write.md). Its review is still running. No console, no BizHawk.
- **Its partner `runs/direct_run_12.json`**: same run behind the menu input of console_run_5. 11 of 15 phases (misses 650, 733, 1200, 1300), 6 of 11 crystal offsets (misses -30, -15, -5, +5, +20). Together 14 of 15 phases and 8 of 11 offsets (`verify/mine_grid.py`, `runs/final/direct/grid/`).
- **Best run with Bowser: `runs/console_run_3.json`**, last input VI 11030 (3:04.4), Grand Star 11036, credits 12518. L4 in a research build (console sound model cm). **Upheld by a skeptic** ([review](reviews/S-15-17-review.md)): 9 of 15 evenly spread phases, 8 of 11 crystal offsets. Main session replay 5 of 5 (`runs/final/cm/`), stereo control clean. Partners: `console_run_4`, `console_run_5`; together 14 of 15 phases (`runs/tmp/grid.py`).
- **Refuted by the same review: "the phase after a cold power-on is fixed" (S-16).** 5 ppm between the two crystals moves it by hundreds of Count. "9 of 9 near the centre" is not a measure of robustness. Judge new hits on the even grid and with `verify/mine_crystal.py`.
- **Release folders:** [door skip](../release/sm64-us-headset-door-skip/README.md) and [The End](../release/sm64-us-headset-the-end/README.md) (.m64 files with partners, videos, write-ups with a time save table). **Emulator as one patch with a player:** [emulator](../emulator/README.md), built from the official ares v148 source and checked. The door skip .m64 was played from power-on in cm (works), rr and ii of plain ares (both miss): `runs/final/cm/pkg_*.txt`.
- **Judge every hit in cm** ([S-16](S-16-console-model.md)): `external/n64headless_cm`, `scripts/cm_play.py`, all 12 phases. rr, ii, ii8, con12 and con28 are all wrong about sound ([S-15](S-15-accu64-sound-model.md)).
- **[S-20](S-20-program-copy-write.md): new kind of write.** The chip copies its own program (IMEM) to memory; the data is constant, only picture and list end must fit. Reviewed. It cannot open the stage select with the pictures we have.
- [S-13](S-13-direct-ending.md): one write that mutes sound and opens the stage select; forced only, confirmed by a reviewer in cm (55 of 55). Input searches: [S-18](S-18-solve-mute-write.md), [S-19](S-19-steer-mute-write.md) (both found runs with the plain debug byte), [S-20](S-20-program-copy-write.md).
- [S-11](S-11-stage-select.md): stage select by input, "The End" at VI 5190, L4 in rr only. [S-12](S-12-robust-fast.md): rf_3, rf_4. [S-14](S-14-console-odds.md): odds, its console machine C0 is refuted.
- The two "run" sections below are history.

## What counts, and where the runs are kept
In this project a run counts if it is **likely possible on real hardware**, uses no outside interface or prior setup (no other saves), and **hits the end. Bowser is optional**, so the ending chosen from the hidden stage select (level 25) counts.
**Every run that could qualify must be stored** in [runs/library](../runs/library/README.md): add it to `entries.json` and run `scripts/library.py`.

## Most trustworthy run: `runs/final/saveflag_run_ac2_checked.json`, L4 in all four settings of our ares build
Copy of `runs/saveflag_run_ac_2.json` ([S-09](S-09-accurate-setting.md)). Last input / Grand Star: both recompilers 11605 / 11611, both interpreters 11608 / 11614, mixed 11603 / 11609 and 11608 / 11614. Reviewer: 8 of 8, stereo controls clean.
- Fails with exact audio lengths in the recompiler setting, with one extra clock per SP DMA row, with 8-byte audio lengths in the interpreter setting, and in BizHawk. So still fragile, not L5, not L6.
- **Which setting is right is open.** ares counts AI_LENGTH in steps of 4; `include/PR/rcp.h:617` and the N64brew register table point to 8 (L1). Check new hits in rr, ii, and with 8-byte lengths (`external/n64headless_xr`, knob a=2, research build).

## Fastest run: `runs/final/saveflag_run_v3_checked.json`, L4 in the recompiler setting only
**Depends on an emulator error:** ares returns old audio lengths in this setting (`ai/io.cpp` readWord, no synchronise). With exact lengths the write is lost. By the project rule it is not a valid result for the real game, only a speed target.
Copy of `runs/saveflag_run_v3.json` (SHA-1 DDD344C3ED46CA7DA45E4B155D89AE3952392BCE). No stand-still ([S-04](S-04-after-write.md)) and the faster moat to castle route (S-02).
| Video frame of | v3 | aw_1 (S-04) | v2, checked copy | Published US movie (no headset menu) |
|---|---|---|---|---|
| Last input | **11018** | 11062 | 15240 | 15852 |
| Grand Star | **11024** | 11068 | 15246 | 15858 |
| Credits | **12506** | 12550 | 16728 | 17340 |

- Replayed by me with `verify/replay_inputonly.py` (all memory writes blocked): v3 once, aw_1 twice with equal logs (`runs/final/v3_mine.txt`, `aw1_mine_a.txt`, `aw1_mine_b.txt`).
  aw_1 also 3 of 3 by the S-04 agent. Stereo control of v3: flags stay 0, Mario never enters the castle (`runs/final/v3_stereo.txt`).
- `runs/saveflag_run_v2.json` was later overwritten by S-02 with a newer route; the copy in `runs/final/` is the one in the video.
- **Main weakness ([S-03](S-03-robustness.md)):** the write depends on audio buffer timing to one sample. Our setting (both recompilers) is the least faithful of the ones tested in
  that value, and one extra clock per SP DMA row loses every known hit. The derail itself is robust, the aim is not. No L5, no L6.
- The comparison with the JP TAS (4:18.983) is not made: other ROM, other emulator, so lag and loading frames may count differently.

## Target
Published 1 Key TAS (TASVideos 7161S): 4:18.983, TASVideos timing, on the **JP** ROM. We have US only, so it cannot be
replayed exactly here. Its movie is in `external/movies/7161S`.

## Working baseline on US: L4
The public US resync of the earlier 1 Key movie (rcombs, TASVideos user file 37135408704300908, of publication 3264M) completes the
game here from power-on, unmodified ROM, controller input only: `verify/replay_m64.py`, three identical logs in
`runs/baseline_us1key_*.txt`. Last input at video frame 15850, 264.2 s or 4:24.2 at 60 per second in our plain ares build. Its author
timed 4:24.32 on console. Any new US run is compared with this file in the same emulator, and with 4:18.983 only by the same method.
The movie file holds 7598 polls but its header says 7563; using the header count cuts off the end and misses the Grand Star.

## Direction
Since 2026-12-25 this project looks for new mechanisms only. Shortening the existing 1 Key route is not a goal. Files `N-01` to `N-05` hold the current
search for new concepts (`N-04` is the review of the first three).

## Hypotheses
| ID | Claim | Level | Status |
|---|---|---|---|
| [H-0001](H-0001-audio-rsp-overrun.md) | A pan of -0.1 or less in headset mode derails the RSP | **L3**, upheld by a skeptic | triggered by input alone, see [natural-trigger.md](natural-trigger.md). With real pictures the game usually freezes right after, but 18 VCUtM inputs survive, see [rsp-natural-pictures.md](rsp-natural-pictures.md). `runs/rsp_survivor.json` was rechecked with separate code (`verify/survive_check.py`, `runs/survive_*.txt`): 2 of 2 power-on replays still running after 900 video frames |
| [H-0001 analysis](rsp-derail-analysis.md) | After the derail, pixels of framebuffer 1 choose the next command and its write address | L2 | steering by screen pixels alone: about 41 bits must match, so not by chance. Six poked pixels do start the ending (L2). Critic's review: large writes ([steer-big-writes.md](steer-big-writes.md)) and player-shaped lists ([steer-rsp-code.md](steer-rsp-code.md)) are dead ends. Sound ([steer-samples.md](steer-samples.md)) cannot hit the 8-byte payload (over 33 bits), but the sound route is not closed for junk-tolerant targets (about 27 bits each) |
| [H-0002](H-0002-early-trigger.md) | The overrun can be triggered early in a run | **L3** at the moat (89.8 s); **L3** in VCUtM (about 84 s), upheld by a critic | 21 VCUtM variants in [early-trigger-analysis.md](early-trigger-analysis.md). `mov_trig_idx1.json` freezes with real pictures; its "keeps running" was only true in the plain build |
| [H-0003](H-0003-write-to-credits.md) | The derailed RSP can write something that starts the credits | L0; the write itself L2 | 8 bytes at 0x8033B250 start the ending, no input needed after. Nothing makes that write by input yet |
| [H-0004](H-0004-stale-vcutm-model.md) | The stale model in VCUtM can be controlled | crash L3, useful effect L0 | dead: one C-left press hangs the game, but nothing the player controls reaches those bytes. A skeptic agreed |
| [H-0005](H-0005-pan-without-pu.md) | A far object triggers the overrun while Mario stays in the map | L1 | dead for early levels. A skeptic found a forced (L2) exception: a very fast bully in LLL |
| [H-0006](H-0006-stage-select-byte.md) | One non-zero byte at `gDebugLevelSelect` opens the hidden stage select, which offers Bowser 3 and the ending | effect L2 (byte forced), write by input L0 | **dead for the audio route.** The glitch's usual 0x20-byte write kills the game at every slot covering the byte (34 of 34 forced trials, `verify/pool_slots.py`); only the rarer 8-byte write works. About 30 bits, 33 with cache loss (estimate) |

## New concepts (tracks started 2026-12-25)
| ID | Question | Result | Status |
|---|---|---|---|
| [N-01](N-01-tolerant-targets.md) | Is there memory where almost any junk is progress? | Yes, one: the save flags and stars of file A, 0x802076F0 to 0x80207708. Forced (L2): 0 deaths, key bit in most trials, cache does not lose the write. By input: 0 hits in 3,103 real derails | target L2, write L0. Reviewed ([N-04](N-04-novel-review.md)): target upheld and stronger, payoff and odds weakened. **Best open lead** |
| [N-02](N-02-cpu-corruption.md) | Can input make the CPU corrupt memory, without the audio bug? | Nothing useful in about 3 process hours. Input-only runs hardly reached parallel universes (5 of 694 trials) | dead on the 1 Key route within that budget, but weak for extreme positions. Reviewer did not rerun the fuzzing. Followed up in N-08 |
| [N-03](N-03-state-machine.md) | Can legal inputs break the level order? | No. Bowser in the Sky needs key 2 in a warp graph that allows any position (L1); 6,435 changed-input trials found no new edge (L3) | dead without corruption, upheld by the reviewer's own warp graph. Already known to players |
| [N-05](N-05-sound-pool.md) | Can sound-driven writes hit a pool of tolerant targets? | 0 hits in 4,886 real button variants. After review only the save block remains: about 25 bits per outcome, 26 to 27 if it must repeat from power-on (estimate) | at or above its 25-bit limit; reviewed, "weakened" |

The save-flag lead after review (all with forced junk, L2):
- After a real, survived derail, junk opened the upper floor for 17 of 17 triggers, 0 of 17 without junk. Mario was moved to the castle door by a RAM
  write. I reran triggers 5 and 7 from plain power-on: same result (`runs/recheck_chain_*.txt`).
- Junk forced later, in Bowser in the Sky, did not stop the Grand Star or credits (8 of 8, movie input, no derail).
- The write gives keys or stars, not an ending. Bowser in the Sky and Bowser 3 still have to be played, and the whole route has not been.
- Saving: N-03's 97.8 s is wrong, because Exit Course is not available after the trigger. Under about 88 s, minus an untimed way out of the moat.
- Odds: about 2^-21 per derail for the address (estimate). Blind search about 1,000 hours per hit, ten times that for a surviving one.
- Save-state searches do not predict power-on results: 8 of 17 survivors freeze when started from a state.

## First complete run with the new method: L4 in ares only, slower than the baseline
`runs/saveflag_run_v1.json` (2026-12-25): controller input only, power-on, unmodified US ROM, headset menu, ares v148 with real pictures.
The audio glitch in VCUtM writes 0x20 bytes over the save flags ([N-06](N-06-pairing.md)), the game stands still for 4180 video frames and then
goes on, the upstairs key door opens, and Mario beats Bowser in the Sky and Bowser 3 ([N-07](N-07-saveflag-route.md) route).
- Last input at video frame 16595, Grand Star 16601, credits 18083. The published US 1 Key movie in the same build reaches the Grand Star at 15858
  (15985 with our headset menu in front, which only the glitch needs). **743 video frames (12.4 s) slower.** Without the stand-still it would be about
  57 s faster (arithmetic, not a run).
- Replayed 2 of 2 by the skeptic's script, and once more by mine with every memory write blocked (`verify/replay_inputonly.py`, `runs/final/`).
- **It works in one emulator setup only.** The same file fails in BizHawk 2.11.1 Ares64 and with our own interpreters: same pictures and Mario, but other
  sound memory, so no write. No L5.
- In 79 random derails from power-on 18 (23 %) went on at once, so the stand-still is not part of the method (`runs/ext_review/surv_*.jsonl`).
- Control: the same input in stereo leaves the flags at 0 and never leaves Castle Grounds.
- The Bowser levels reuse the baseline movie's input (someone else's TAS); credit it.
- Not known: whether a console survives the glitch, or stands still as long. ares gives reserved RSP opcodes and DMA timing its own way. No L5 or L6.

[N-08](N-08-cpu-extreme.md) (CPU corruption at extreme positions): 3,048 input-only trials, 1,990 beyond 32,767, no out-of-place store. Dead. The review found
the coverage thinner than the counts suggest (78 % of the far trials started far already). N-06, N-07 and N-08 are reviewed.

Video of the run: `runs/video/saveflag_run_v1.mp4` (`scripts/video/record.py`).

Tracks at 5:00 AM on 2026-12-26:
- Reviewed, upheld: S-01 (two new pictures, b8ef2c8e and 6859f5c9; `fast_3` Grand Star 11034, `fast_4` 11611) and S-02 (route). S-03 weakened: its BizHawk flag change is a sweep over nearly all RAM, not a hit. Survival of b8ef2c8e carries over to the interpreters and BizHawk, the aim does not.
- Done and reviewed: S-04 (no stand-still; the reviewer replayed aw_1 and v3 twice each, both hold at L4, recompiler setting only) and S-05 (setup 35 VI shorter at the derail, L4 for the derail, no key hit on it yet).
- Reviewed, upheld: S-07 (exit 133 VI faster than v3 at Castle Grounds, L4 for derail and exit, no key hit yet; only heads 1 and 2 of `h22a.json` are usable).
- Reviewed, on hold: S-06 (S-05 setup). One find, flags a58c638c at VI 4976 (L4 for the write), but the game stands still and 112 stars cost more than the 35 VI gained.
- Reviewed: S-08 (hit on the S-07 exit works, full run 11819 / 11825, slower because of a full moat and 57 stars; one setting only), S-09 (first run in the interpreter setting; explanation weakened),
  S-10 (stage select byte 0x8032D58C: opens in 150 of 156 forced tests when Mario has a floor, corrects N-01 and H-0006 for that case; about 50 s possible, L2, no input hit).
- Running since 5:00 AM: S-11 (stage select by input), S-12 (fast route in the accurate settings).
- Technical breakdown of the glitch, frame by frame, with platform guide: [SUMMARY.md](SUMMARY.md), checked by three agents. Data: `runs/glitch/`, `scripts/glitch_trace.py`, `scripts/glitch_deep.py`.

## Facts checked by running the US ROM (input only, headless ares v148 core)
| Fact | Value | Source |
|---|---|---|
| Earliest arrival in Castle Grounds found so far, stereo, mashing Start | game frame 172, video frame 710 | `scripts/to_castle.py` |
| First control after the intro, stereo | game frame 1648, video frame 3662 | `runs/castle_stereo.json` |
| First control after the intro, headset selected in the menu | game frame 1706, video frame 3785 | `runs/castle_headset.json` |
| Cost of that headset detour (not optimised) | 123 video frames, about 2 s | difference of the two |

## Tools
- `scripts/n64.py`: headless console with breakpoints, RSP DMA log, save states. `scripts/tas.py`: input recorder.
- `scripts/pan_probe.py`, `scripts/pan_sweep.py`: forced-state RSP tests (research only).

## Open setup checks
- Replay of the published TAS: not done, because we only have the US ROM. The US resync below replaces it as our working baseline.
- libsm64 against the emulator: not done.
- The headless core has no picture (built without Vulkan) and its RDP only counts commands, so framebuffer contents and
  RDP timing are not realistic. Anything that depends on them needs a check in full ares or BizHawk Ares64.
