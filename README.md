This run's .m64 was stolen by SuperMochi64 on twitter. The original is executed by @JimmyRu32318565.

https://youtu.be/GU750lupDjM?is=4v6qZT4IG6k5cb7l


# Super Mario 64 (US): two tool-assisted runs with the headset sound glitch

| Run | Time | Ending | Write-up and input files |
|---|---|---|---|
| **Door skip** | **3:04.4** | no keys needed, Bowser in the Sky, last Bowser fight, credits | [release/sm64-us-headset-door-skip](release/sm64-us-headset-door-skip/README.md) |
| **Straight to The End** | **1:27.4** | hidden stage select, "The End" screen. No Bowser, no credits | [release/sm64-us-headset-the-end](release/sm64-us-headset-the-end/README.md) |

Time is from power-on to the last controller input. Both runs start at power-on with an empty save, use controller input only and an unmodified US ROM.

**Please read this first:**
- These are **tool-assisted runs (TAS)**, not human play, and not record claims.
- They have run in **one emulator only**: ares v148 with our changes to match sound timing measured on real consoles. In normal ares the glitch misses. **They have not run on a console yet.**
- Whether the second run counts as finishing the game is up to you. It picks the ending from a menu the developers left in the game.

## Compared with the 1 Key TAS
Same emulator, same settings. The other run is the older US 1 Key TAS (4:25.1 here), not the published record.

| | Door skip | Straight to The End |
|---|---:|---:|
| Extra time for headset sound and the glitch | -4.2 s | -5.0 s |
| Extra time to get back into the castle | -6.7 s | - |
| Key skipped, with its Bowser fight and the way there (the 1 Key TAS gets one key) | +90.7 s | +90.7 s |
| After that | +0.9 s (shorter way upstairs) | +92.0 s (rest of the game skipped) |
| **Saved in total** | **80.7 s** | **177.7 s** |

Each write-up has the full table by section.

## How it works, in short
1. The menu sets the sound to Headset.
2. Mario gets extremely fast in the Vanish Cap level and ends up far to the left of the camera.
3. The game calculates a stereo position outside its limits, and the sound chip starts to read the picture on screen as commands.
4. With the right picture and sound, those commands write to a useful place in memory: the save data (door skip) or the stage select switch (The End).

This is memory corruption, not arbitrary code execution. The full story, with every address, frame and pixel: **[research/SUMMARY.md](research/SUMMARY.md)**.

## Try it
You need Windows and your own US copy of the game (SHA-1 `9bef1128717f958171a4afac3ed78ee2bb4e86ce`). No ROM, save state or memory dump is in this repository.

Build steps and the player: **[emulator/README.md](emulator/README.md)**.

## Help wanted
- **A test on a real console.** This is the big open question. [What to check, step by step](research/SUMMARY.md#checklist-for-a-new-platform).
- A test in a second emulator with exact sound chip emulation.
- A replay by someone else with the files here.

If the glitch misses, that is useful too. Please note the console type, cartridge or flash cartridge, and what happened.

## What is in here
| Folder | Content |
|---|---|
| `release/` | the two runs: input files (`.m64`) and write-ups. The videos are too large for git and are attached to the GitHub release |
| `emulator/` | the changes to ares as one patch, build script, player |
| `research/` | [summary](research/SUMMARY.md), [index](research/INDEX.md), one note per idea, including those that failed, and the reviews |
| `runs/` | [run library](runs/library/README.md) with grades and checksums, and the test logs |
| `scripts/`, `search/`, `verify/` | the research code as it was used |
| `.claude/`, `CLAUDE.md` | the working rules and instructions the AI followed |

The research code is not polished. It expects the project in `C:\data\N64`. Run `python scripts/set_root.py` once to change that to your folder. Some scripts also need tools that are not included, such as a build of the SM64 decompilation for the symbol map. The notes name many logs and pictures under `runs/` that are not here: only the logs of the main runs are.

**Evidence levels in the notes:** L0 idea, L1 found in the source, L2 worked from a forced state, L3 worked by input from a reachable state, L4 full input file from power-on, L5 also in a second emulator, L6 on a console. Both runs are L4.

## Credit, licence and how AI was used
- People and projects this builds on: **[CREDITS.md](CREDITS.md)**. The most important ones are StevenNL2000 and Ridley Combs (rcombs) for the headset glitch, Ridley Combs for the Accu64 console measurements, and the authors of the 1 Key TAS, whose input makes up the start of both runs and the Bowser levels of the first.
- Our own code and texts: MIT, see [LICENSE](LICENSE). Parts from others keep their licences ([ares](LICENSE-ares.txt), the 1 Key TAS).
- A person set the goal and the rules. An AI (Claude, by Anthropic) did the research, wrote the scripts and texts and ran the searches. The reviews in `research/` were done by other instances of the same AI, so they do not replace a check by a person.
- Super Mario 64 belongs to Nintendo. This project is not connected with Nintendo.
