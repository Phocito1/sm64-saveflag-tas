---
id: S-14
title: How likely are the stored runs on a real N64, and what decides it?
level: L1 for hardware behaviour (sources). L2 for phase and cloud batteries (own states, changed emulator timing). L4 for the new files (power-on, input only) in ii8, a changed emulator
version: us
status: reviewed by a skeptic (2026-12-26). Upheld - the glitch is likely, the aim of the stored runs is not. Refuted - that C0 is the machine the documents describe, and that cand_h602_12 is a better file for a console than rf4. See the review
time_saved_estimate: none (a check, not a faster run)
---
# S-14 Console odds

2026-12-26. US ROM only. Headless ares v148 built as `external/n64headless_co` (patch in `scripts/co_ares/`), 4 MB, empty save.
VI = video frame from power-on (about 59.826 per second). Scripts `scripts/co_*`, data `runs/co/`.

## Claim
At least one stored run is likely to work on a console.

## Disproved if
A hardware behaviour we can source is contradicted and changes the result, or the battery share is near zero.

## Search budget
4 hours, at most 3 emulators beside ss_/rf_ searches, 8 afterwards.

## Machines
- **ii8** = both interpreters, sound length in steps of 8 bytes. The model used by S-12.
- **C0** = ii8 + sound clock tied to the video clock (knob 4) + sound chip DMA at the measured 3.7 bytes per CPU clock (knob 5 = 339). ~~This is what the documents say.~~ (Wrong: it rounds the length down and uses divider 1521, see the review.) It is still a model: cache, memory bus and picture chip times are rough.

## Answer
1. **The glitch itself is likely on a console.** It started in every play, and no source contradicts a step of it.
2. **The aim of the stored runs is not likely.** They only hit with a sound clock that the documents contradict. With plausible console timings rf3 works in 1 of 60 cases and rf4 in 2 of 60. stagesel_direct_1, v3 and ac2 have 0 of 32, 0 of 16 and 0 of 16 sound phases.
3. (Review: not better in the console sound model `cm` of S-16, 1 of 12 phases against 4 of 12 for rf4.) **A better file exists: `runs/co/cand_h602_12.json`.** It uses an old hit of S-12 with the route of rf4. It works in **11 of 44** held-out timings (25 %), against 3 % for rf4. It reaches the credits from power-on in ii8: last input VI 11594, Grand Star 11600.
4. **From power-on under such timings it worked in 2 of 17** (12 %). That is lower, because lag before the level also moves the hit: in 8 of the 17 the glitch used the other sound buffer, where no stored hit works. Take 12 % as the better number; it is a small sample.
5. **Several files are better than one.** At least one of five files works in 18 of 43 held-out timings (42 %).
6. None of this is a chance on a real console. It says how often the file survives when timing moves inside the range the sources allow.


## 1. Where the runs leave normal behaviour
Traced from power-on with an instrumented core: rf3, rf4 (ii8) and stagesel_direct_1 (rr). Files `runs/co/trace_*.json`, reader `scripts/co_odd.py`.

| What happens | Seen in | ares | Hardware | Verdict | Changes the result? |
|---|---|---|---|---|---|
| Sound chip memory (DMEM) address wraps at 4 KB, odd addresses allowed | all | wraps | same ([n64brew RSP](https://n64brew.dev/wiki/Reality_Signal_Processor/CPU_Core)) | confirmed | yes, it is the glitch |
| Long DMA, 256 rows, wraps inside DMEM | all | `rsp/dma.cpp:28-75` | same ([n64brew interface](https://n64brew.dev/wiki/Reality_Signal_Processor/Interface); [n64-systemtest](https://github.com/lemmy-64/n64-systemtest) has a multi-row wrap case) | confirmed | yes |
| The skip between rows (0xFF8 here) | all | `rsp/dma.cpp:70` | documented the same, [MiSTer](https://github.com/MiSTer-devel/N64_MiSTer) adds the skip per row too. No console test with a skip found | likely | yes, it aims the read at the picture |
| Jumps to addresses with low bits set or above 4 KB | all | low bits dropped | systemtest `op_jr_jalr.rs` expects the same | confirmed. Was "unknown" in S-03 | yes |
| DMEM written while the long DMA runs (16 words at 0x320) | all | last writer wins | order inside the DMA not documented | no matter: the last row overwrites them about 2 ms later | no |
| Reads above 8 MB | rf3, rf4, in later tasks. **Not in stagesel_direct_1** | 0 (`rdram/rdram.hpp:13`) | zero, but odd values in part of the space ([n64brew RDRAM](https://n64brew.dev/wiki/RDRAM_Interface)). By my sums our addresses lie outside that part if it starts at offset 0 | likely | only whether the game lives on |
| Write above 8 MB | rf3 | dropped (`rdram/rdram.hpp:81`) | ignored | likely | no |
| Picture must be finished before it is read | all | picture chip takes no time (`rdp/rdp.cpp:29-35`) | the picture read was drawn about 100 ms before | likely fine | no. A slip by one frame of the sound list would read another picture |
| Reserved instructions, jump in a delay slot, writes to the picture chip, DMA started on a waiting DMA, task that never ends | **none found** in any of the three runs | | | | |

**So no step of the glitch itself is contradicted by a source.** All bad tasks end by the normal stop instruction, 3.2 to 5.3 ms long.

## 2. Timing
| What | ares | Hardware | Verdict | Effect |
|---|---|---|---|---|
| Sound length register | steps of 4 bytes (`ai/ai.cpp:46`), old values in rr | steps of 8 ([n64brew AI](https://n64brew.dev/wiki/Audio_Interface), `include/PR/rcp.h:617`, MiSTer) | **contradicted**, fixed in ii8 | kills v3, ac2 and the stage select runs |
| Sound clock | period cut to whole clocks: 5858 instead of 5858.193 (`ai/io.cpp:62`) | video clock / (rate + 1) (n64brew AI, MiSTer) | **contradicted**, also in ii8 | 13.7 samples of error between the level load and the glitch. **rf3 and rf4 lose their write when it is fixed** |
| Sound chip DMA speed | 5.33 bytes per CPU clock (`rsp/dma.cpp:24`) | 3.7 (n64brew; [hcs64](https://hcs64.com/dma.html)) | contradicted | alone enough to lose the useful write of rf3 and rf4 |
| Cache misses | flat 40 clocks (`cpu/dcache.cpp:7`) | depends on the memory bus | contradicted, true size unknown | list end and lag |
| Picture chip time | 0 | several ms per frame | contradicted | lag, and which of two sound buffers is used |
| Two crystals (video and system) | fixed ratio | drift some 10 ppm, never the same twice ([blog](https://www.modretro.com/blogs/blog/fpga-development-deep-dive), [forum](https://tasvideos.org/Forum/Topics/25847?CurrentPage=3)) | | noise of a few clocks |

Movement is safe: SM64 reads the pad once per game loop, so lag does not break inputs. It is one of two N64 games that replay reliably on a console ([TASVideos](https://tasvideos.org/Forum/Topics/22449)).

### What decides the aim
1. The aim is the end of the sound list. It depends on the sizes of the sound buffers.
2. The size is a pure function of the samples still unplayed when the game asks (`external/sm64/src/audio/external.c`, `create_next_audio_frame_task`). My model gives **782 of 782** sizes right for rf3 and rf4 (`scripts/co_phase.py`).
3. **At each level load the sound runs dry and starts again. Everything before that is forgotten.** The last one before the glitch is at VI 4219 to 4221.
4. **The new start is tied to the game, not to a free clock.** The game sends the first buffer in the same function that reads the length, once per frame. Sound and picture use the same crystal, so they do not drift apart. Over 12 small-noise power-ons the start differed by at most one step of 2 samples (`runs/co/spread.jsonl`).
5. What is left is how late the sound thread runs after each picture interrupt, about 782 times. An answer near a step edge flips on a few clocks.

## 3. Batteries
"Usable" = the write gives a key or door bit **and** the game goes on. Settings of each play are in the logs.

### 3a. One change at a time, from power-on (`scripts/co_battery.py`, `runs/co/battery.jsonl`)
Input only, cut at VI 5250 (5400 for the stage select).

| Run | Plays | Glitch starts | Write | Write and game goes on | Works in |
|---|---|---|---|---|---|
| saveflag_rf3 | 31 | 31 | 7 | 5 | ii8, p:1, p:8, s:1, s:8 |
| saveflag_rf4 | 31 | 31 | 9 | 5 | the same five |
| saveflag_ac2 | 8 | 8 | 5 | 1 | ii8 with noise seed 1 |
| saveflag_v3 | 8 | 8 | 0 | 0 | |
| stagesel_direct_1 | 8 | 8 | 0 | 0 | |

- p and s only add a few clocks per DMA. **Every play with the right sound clock, the measured DMA speed, more cache time or picture chip time lost the useful write of rf3 and rf4.**
- Noise of 0 to 1 clock per cache miss also loses it in ii8. So the ii8 result of S-12 is one lucky timing.

### 3b. All sound phases (`scripts/co_phasebat.py`, `runs/co/phase.jsonl`, L2)
C0, the sound clock held back by 32 (ac2, v3: 16) steps over one full turn after the level load.

| Run | Glitch | Write | Usable |
|---|---|---|---|
| saveflag_rf3 | 32 of 32 | 7 | 0 |
| saveflag_rf4 | 32 of 32 | 3 | 3 (9 %) |
| saveflag_ac2 | 16 of 16 | 12 | 0 (the game stops) |
| saveflag_v3 | 16 of 16 | 0 | 0 |
| stagesel_direct_1 | 32 of 32 | 0 | 0 |

### 3c. The cloud (`scripts/co_cloud.py`, `runs/co/cloud*.jsonl`, L2)
A power-on play is saved at VI 4100. From there each machine gets its own timing: DMA speed, cache time, picture chip time 0 to 12 ms, cartridge time, crystal and noise ("wide").

| Input | Machines 0 to 59 | Held out, 16 to 59 |
|---|---|---|
| rf3 | 1 of 60 | |
| rf4 | 2 of 60 | |
| h605_1 | 4 of 60 | |
| h602_9 | 2 of 60 | |
| **h602_12** | | **11 of 44** |
| h601_3 | | 5 of 44 |
| h121_0 | | 4 of 44 |
| h602_13 | | 2 of 43 |
| h603_12 | | 1 of 44 |

- The five files were picked from 42 stored hits on machines 0 to 15 (`cloud_all.jsonl`) and then tested on machines 16 to 59 (`cloud_hold.jsonl`). On the first 16 some hit worked in 11 of 16.
- **All usable writes come from list ends 0x1D1E10, 0x1D1E18, 0x1D1E20 or 0x1D2008, in the first sound buffer.** In about 1 of 5 held-out plays the glitch runs in the other buffer, 0x3200 bytes higher, where nothing stored works.
- With the timing of C0 fixed and only noise added: rf3 0 of 24, rf4 0 of 24.

### 3d. The best file from power-on (L4 on changed emulators)
`runs/co/po_h602_12.w*.json`: `cand_h602_12.json` played with `co_play.py`, input only, no state, with the timing of wide machines 3, 10, 14 to 24 and 28 to 31.
- Glitch 17 of 17. Usable 2 of 17: machines 21 and 22. Other buffer 8 of 17.
- `po_h121_0.w*`: `cand_h121_0.json` on machines 5, 7, 9 and 14: 0 of 4.
- Machines 3, 10, 14 and 15 worked in the cloud and failed here. **A cloud result does not tell which console works from power-on, only how solid the file is.**
- On machine 21 the whole file runs to the credits: last input VI 11606, Grand Star 11612, 1 of 1 (`full_h602_12.w21.json`).

### Does one console repeat itself?
- Partly. With noise of 0 to 1 clock, 24 plays of rf4 gave 2 results (17 and 7), rf3 gave 3 (13, 7, 4). With 4 times the noise it is much the same.
- Machine 10 with cand_h602_12: 8 of 8 noise seeds gave the same usable write (`cloud_rep2.jsonl`).
- With large noise (0 to 16 clocks per miss) rf4 gives 6 results, the commonest 4 of 16.
- Same machine played again: 95 of 142 gave the same result. This was not planned: a fraction of a clock is not in my save state, so a replay is not exact.
- **From power-on the lag also changes.** With tiny noise the level loads at VI 4200, 4201 or 4202 (`spread.jsonl`), and an odd shift changes the sound buffer. Expect up to half of the tries to be lost to that alone.
- So a console will show a few results again and again. A file is either hopeless there or works in a good part of the tries. **Try 10 times, then change the file.**

## 4. New files
All from power-on, input only, made with `scripts/co_join.py` (S-12 hit + route of rf4). Flags 4a17278e, 64 stars. Times are last input / Grand Star in VI.

| File in `runs/co/` | ii8 | C0 | SHA-1 |
|---|---|---|---|
| **cand_h602_12.json** | 11594 / 11600, credits | C0 not run. Machine 21: 11606 / 11612, credits | 1CFD4A60724317F6B9F160AF27AC7B771C291FF6 |
| cand_h602_9.json | 11594 / 11600, credits | **11596 / 11602, credits, 2 of 2** | 9F3423207DF96BE7E4509E2A4DBFC384860ACD31 |
| cand_h601_3.json | 11594 / 11600, credits | not run | 0D488A15A275F9C74BEE3E75D9F85933E9BB8B46 |
| cand_h602_13.json | 11594 / 11600, credits | not run | 7258908E13849E020ADC6CECF942E93FF0D8768A |
| cand_h603_12.json | 11594 / 11600, credits | not run | 94A236715BF7323DAA4903384E32A02BED53EBDE |
| cand_h605_1.json | 11594 / 11600, credits | not run | BE16BC989687BDDCEE08795B4F1EB80188608549 |
| cand_h121_0.json | 11594 / 11600, credits | not run | EA5ABB92B055FE156A8E586A54C9A466FCAD4072 |

- **cand_h602_9 is the first file that finishes in C0**, the machine the documents describe. But only without noise: 1 of 24 with noise.
- Stereo control of cand_h602_9 in C0: no glitch, flags 0, no Grand Star. It fails in ii and rr (glitch, no write).
- Played with `scripts/co_play.py`, which writes no game memory. Not checked with `verify/xr_play.py` or by a skeptic.

## 5. Score for the search agents
1. **Main score:** share of usable plays in `co_cloud.py <n> <N> 60 mode=wide from=16`. rf3 and rf4 have 2 to 3 %, h602_12 has 25 %. Pick on machines 0 to 15, report on 16 to 59.
2. **Search in C0, not in ii8** (knobs `x3:2,x4:1,x5:339`). ii8 aims at the wrong sound.
3. **Prefer a sound that ends in one place, then find the picture for that place.** The commonest end of rf4 is 0x1D1E18 (18 of 60), of h601_0 0x1D1E38 (20 of 60), of rf3 0x1D2038 (13 of 60). A picture that writes there would work that often at best.
4. **Prefer a picture that writes for several list ends** (steps of 8 bytes) and for many RSP states. A second picture part for the other sound buffer matters most: from power-on it was used in 8 of 17 plays.
5. Shorter time between the last level load and the glitch means fewer length reads that can flip. It is 782 frames now. (L0)

## 6. Console tests
**Controller only (cheapest):** play `cand_h602_12.json` 10 times from a cold start with an empty save, then cand_h602_9, cand_h601_3, cand_h602_13 and `saveflag_rf4.json`. The result shows about 84 s after power-on:
- star counter jumps to 64: hit. Let the file run to the end.
- game stops, or goes on with 0 stars: miss. Note which one, and how often each comes back. That alone measures how well a console repeats itself.
- no sound glitch at all: then the glitch itself is in doubt.

**Homebrew (separate, not a run):** (1) read the sound length register in a loop and check for steps of 8. (2) Start a DMA of 256 rows with skip 0xFF8 and compare memory. (3) Time that DMA. (4) Read RDRAM above 8 MB at the addresses in section 1. (5) Log the unplayed length at each picture interrupt over 800 frames and 20 power-ons.

## 7. Failures and limits
- The cloud starts from one state at VI 4100. It leaves out lag from the first 70 seconds.
- Ranges of the wide cloud are my choice inside the sources. No console measurement of cache or picture chip time was available.
- `co_battery.py` flags "write" for any key or door bit. "Usable" also needs a living game.
- First battery (3 plays) stopped and restarted. The first repeat test crashed after one play per machine.
- For a few minutes 8 emulators ran while other tracks worked. No ss_ or rf_ search was seen then.

## Experiments
| Date | Engine | Command | Seed | Result |
|---|---|---|---|---|
| 2026-12-26 | n64headless_co, ii8 and variants | `co_battery.py full` and `quick` | 1 to 22 in the knobs | section 3a |
| 2026-12-26 | same, C0 | `co_phasebat.py` | none | section 3b |
| 2026-12-26 | same, C0 and wide | `co_cloud.py` | machine number | section 3c |
| 2026-12-26 | same | `co_spread.py` | 101 to 112, 201 to 204 | level load VI 4198 to 4202, same sound start |
| 2026-12-26 | same | `co_play.py ... full=1` | none | section 4 |

## Conclusion
Not disproved: the glitch is likely on hardware. **Disproved: that a run in the library is likely to work as it is.** Their share is near zero once the sound clock is right.
~~cand_h602_12 is the best thing to try on a console now. Next: search in C0 with the score of section 5.~~ Review: search and score in `cm` (S-16), not in C0.

## Review (skeptic, 2026-12-26, 12:50 to 2 PM)
Own scripts `verify/dz_play.py` (bare library calls, no write, state or hook function is ever looked up), `dz_recount14.py`, `dz_sum.py`; also `verify/xr_play.py`. Logs and pictures in `runs/dz_review/`. Every play is a fresh process from power-on, ROM hash checked, empty save, controller input only.

**Verdict: the files do what the page says in the settings it names. But the settings are not the documented console, and the new "best" file loses its lead in the better model.**

### Full replays (last input / Grand Star / credits, VI from power-on)
| File | Setting | Result |
|---|---|---|
| all seven `cand_*` files | ii8 (`xr_play.py`) | 11594 / 11600 / 13082, 1 of 1 each, 64 stars, flags 4a17278e |
| `cand_h602_12` in stereo (22 menu polls changed) | ii8 | no glitch, flags 0, no Grand Star |
| `cand_h602_9` | C0 | 11596 / 11602 / 13084 |
| `cand_h602_12` | wide machine 21 | 11606 / 11612 / 13094 |
| `cand_h602_12` | C0, to VI 5700 | no write, game goes on |
| `cand_h602_12` | `cm`, phase +23 | 11596 / 11602 / 13084 |

Pictures of the Grand Star and the credits: `pic/xr_h602_12_grandstar.png`, `pic/xr_h602_12_credits.png`, `pic/c0_h602_9_credits.png`. SHA-1 values are right. Level L4 in research builds of one emulator.

### Main error: C0 is not what the documents say
Accu64's console measurements (S-15 at 10:35 AM, S-16 at 12:48 PM, and Accu64 `docs/ai.md`, `docs/qualification/ai.md`, which I opened) contradict two parts of C0:
1. The length is never 0 while sound plays: the last 8 bytes stay visible. C0 rounds down, so it is 8 bytes too low about half the time.
2. DACRATE 1520 plays with a divider of 1522. C0 uses 1521. (The N64brew formula says 1521; the console measurement is the better source.)

The way a start from idle takes two beats at once is missing too. So every share in sections 3 and 5 was measured on machines whose sound is wrong in the same way. **"Search in C0" is bad advice. Use `cm`.**

### The seven files in the console sound model `cm`
"Works" = door bit written and the game goes on. To VI 5700.

| File | 0 | +30 | -30 | 366 | 733 | 1099 |
|---|---|---|---|---|---|---|
| rf4 (S-16; I repeated +30) | no | **works** | **works** | no | no | no |
| h602_12 | no | no | no | no | no | stops |
| h602_9, h601_3, h602_13, h603_12, h605_1, h121_0 | no | no | no | no | no | no |

- h602_12 at finer phases inside the measuring error (-22, -15, -7, 8, 15, 23): works at +23 only. That is **1 of 9 inside the error, where rf4 has 4 of 9** (S-16).
- In con12 and con28 h602_12 and h602_9 fail as well.
- So the file is worth storing (it finishes from power-on in several settings), but **rf4 stays the first file to try**. The seven files together cover only one of these phases.

### Is the share oversold?
- The counts hold: 11 of 44 held out, 2 of 17 from power-on, 18 of 44 for five files and 2 of 44 for h602_13 (the page says 43; the log has 44 machines for every file). 95 % ranges: 11 of 44 is 15 to 39 %, 2 of 17 is 3 to 34 %.
- The text says that these are not console odds. Good. But section 5 uses 25 % as the yardstick, although the page itself found 12 % from power-on.
- **All 11 usable plays have the same list end, 0x1D1E10.** The file does not stand more timings. Its sound lands on its one good place more often on these machines. In `cm` it lands at 0x1D1DF8, 0x1D1E08 or in the other buffer.
- The ranges are plausible for DMA speed, crystal and picture chip time. They leave out the sound start phase, the rounding and the divider, which S-16 shows to decide the result within about 7 Count.
- The rule "an odd shift of the level load changes the sound buffer" is too strict. In the 21 power-on plays the odd ones used the first buffer in most cases, but 4215 and 4219 used the second, and 4210 and 4220 used the first.

### Sources opened
N64brew (Audio Interface, RSP Interface, RSP CPU Core, RDRAM Interface), n64-systemtest `op_jr_jalr.rs`, hcs64 DMA page, ModRetro blog, both TASVideos threads: they say what the table claims, with these limits:
- ModRetro gives 30 ppm for the video clock. The TASVideos page gives no number, only "relative phase".
- "Replays reliably" for SM64 is one moderator's statement of 2021 (for SM64 and MK64), about normal play, not about this glitch.
- **Missed:** N64brew says reads above 8 MB do not update the bank status and "can cause out-of-sync errors". The later bad tasks of rf3 and rf4 read at 0x850840 and 0xB0xxxx to 0xB8xxxx. Whether the game lives on there is less sure than "likely". `stagesel_direct_1` has none. The traces show no access between 4 and 8 MB, but they keep only one address per instruction, so an effect of the Expansion Pak is not ruled out.
- **Missed:** some undefined RSP words act on a console (S-15, S-16). The traces of this page saw none, but in other settings S-16 saw rf3 run up to 41 undefined words. None was of an acting kind.

### Not checked
MiSTer source, the 782 of 782 sizes, the batteries 3a and 3b (counts only: they hold), the DMA skip on a console.
