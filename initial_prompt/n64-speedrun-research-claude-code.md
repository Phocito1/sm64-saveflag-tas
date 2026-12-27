# N64 Speedrun Exploit Research: Working Guide for Claude Code

**First target:** Super Mario 64 (SM64), fastest possible completion
**Facts checked:** 2026-12-25. Records and tools change quickly, so re-check section 2 before relying on it.

**For the human:** put this file in the root of an empty repo, start Claude Code there, and paste the prompt in section 11. Do not rename it to `CLAUDE.md`. That file loads into every session, and this one is too long for that. The prompt has Claude Code write a short `CLAUDE.md` instead.

**For Claude Code:** sections 1 and 7 are rules. Everything else is reference. Section 10 contains files for you to create.

---

## 1. Goal and rules

Find new ways to finish the game faster using only what a player could send through the controller ports of an unmodified game. Glitches, memory corruption and arbitrary code execution (ACE) are all allowed when controller input causes them.

| | Final run | Research only |
|---|---|---|
| Controller input, including frame-perfect TAS input | Yes | Yes |
| ACE or memory corruption triggered by input | Yes | Yes |
| Save data created by earlier legitimate play | Yes, but label it as a separate category | Yes |
| Emulator save states | No, the run starts at power-on | Yes |
| Writing to RAM, GameShark codes, hacked save files | **No** | Yes, to test an idea |
| Modified ROM | **No** | Yes, for logging and instrumentation |
| Behavior that exists only because an emulator is wrong | **No** | Record it and discard it |

These rules line up with the [TASVideos movie rules](https://tasvideos.org/MovieRules): runs start from power-on or SaveRAM, a SaveRAM start needs a verification movie that creates the save, RAM and ROM modification is not allowed in standard runs, and ACE is accepted for fastest completion.

**Definition of done:** an input file that starts at power-on, reaches the ending on an unmodified ROM, and beats the baseline in section 2 using the same timing method.

**Always state the timing method.** SM64 game logic runs at 30 frames per second, while video runs at about 60. TASVideos times from power-on to the last required input. Human (RTA) leaderboards use their own start and end points. Never compare times across methods without saying so.

---

## 2. Where SM64 stands

| Item | Status | Source |
|---|---|---|
| Fastest published TAS ("1 Key") | 4:18.983. The original `.m64` is about 4:16.4 and a console playback is titled 4:15.77 | [TASVideos](https://tasvideos.org/Games/Sm64), [video](https://www.youtube.com/watch?v=fXT7Wyt94Ek) |
| Human 0-star record | 6:14.19, Suigi, 2025-12-30 | [Leaderboard mirror](https://supermario64.com/leaderboards) |
| ACE | Announced 2026-11-25 by StevenNL2000, with rcombs also credited for the exploit. rcombs built a proof-of-concept credits warp in 2:19.88 | [Forum summary](https://forum.tfreedom.org/t/arbitrary-code-execution-in-super-mario-64/1675), [TAS listing](https://www.nicozon.net/watch/sm47105289) |
| Limits of that ACE run | It used a hacked save file and was not consistent on real hardware. The setup needed the penguin race star in Cool, Cool Mountain and no other star from that course. About 3 of 30 early attempts worked | Same two sources |

**What this means:** the 2:19.88 run does not meet the rules in section 1, because of the hacked save. The gap to the published TAS is about 1 minute 59 seconds. That is a rough budget for reaching the same state legitimately. It is only rough, because the two times may use different emulators and timing methods.

**Not confirmed. Check these first:**

- The discoverer's [technical write-up (PDF)](https://files.gamingto12.me/132c7f070f58.pdf) could not be opened while this guide was being written. The exact root cause is therefore **not described here**. Do not guess it. Read the PDF.
- A 2026-11-29 forum post says the setup had moved closer to working on an unmodified cartridge. No later status was found. Someone may already have a clean run.
- How leaderboards will classify ACE runs was not found.

**Useful precedent:** on 2026-12-24 and 25, Mikola Lysenko published a Super Mario Bros. (NES) ACE run of about 57 seconds, [built mostly with Claude](https://pasqualepillitteri.it/en/news/47024/claude-assisted-exploit-beats-super-mario-bros-57-seconds). Three things carry over:

1. The work ran through a fast, scriptable, deterministic emulator, not through screenshots of gameplay.
2. It built on existing community routes and search tools.
3. The best-documented version of the chain was ordinary memory corruption: an unchecked 63-byte buffer overflowed, a counter was corrupted, a cleanup loop ran too far, and a return address was damaged.

---

## 3. Choose the right engine for the question

This choice matters more than any other. A wrong choice produces convincing false results.

| Engine | Use it for | Do not use it for |
|---|---|---|
| **libsm64** through [Wafel](https://github.com/branpk/wafel) or [sm64-tas-scripting](https://github.com/TylerKehne/sm64-tas-scripting) | Movement, collision, random numbers, object behavior, large input searches | **Memory corruption or ACE.** It is the game compiled as a native PC library. Pointers, memory layout and machine code all differ from the N64 |
| **[Mupen64-rr-lua](https://github.com/mupen64/mupen64-rr-lua)** | Building and replaying `.m64` runs, Lua scripts, RAM watching. The SM64 TAS community standard | Exact lag timing, or final proof of ACE |
| **[BizHawk](https://tasvideos.org/Bizhawk)** (Mupen64Plus or Ares64 core) | Second opinion on a run, and `.bk2` files, the format TASVideos prefers for N64 | Fast searches |
| **[ares](https://github.com/ares-emulator/ares)** | ACE debugging. It models the CPU instruction and data caches and has a GDB server | Fast searches |
| **Real N64** with input playback | Final proof | Exploration |

Rule of thumb: **physics question, use libsm64. Memory question, use an emulator. "Is it real?", use a console.**

---

## 4. Tool catalog

### Source code and reverse engineering

| Tool | What it gives you | Notes for Claude Code |
|---|---|---|
| [n64decomp/sm64](https://github.com/n64decomp/sm64) | Full C source that rebuilds byte-identical JP, US, EU, Shindou and iQue ROMs | The main research asset. Build on Linux or WSL. The build also writes a `.map` file with every symbol address |
| [Ghidra](https://github.com/NationalSecurityAgency/ghidra) + [N64LoaderWV](https://github.com/zeroKilo/N64LoaderWV) | Disassembly and decompilation of N64 ROMs and RAM dumps | Low priority for SM64, essential for games without a decomp. Match the loader to your exact Ghidra version |
| [GhidraMCP](https://github.com/LaurieWired/GhidraMCP) or [ghidra-mcp](https://github.com/bethington/ghidra-mcp) | Lets Claude Code query Ghidra directly | Both have headless modes. Each release supports a specific Ghidra version, so check compatibility with the loader first |
| `mips-linux-gnu-objdump`, `gdb-multiarch` | Real machine code, live debugging | C source hides delay slots, stack layout and register contents. ACE work needs the assembly |

### Running, watching and editing

| Tool | What it gives you | Notes for Claude Code |
|---|---|---|
| [STROOP](https://github.com/SM64-TAS-ABC/STROOP) | Live view of Mario, objects, triangles, camera and memory | Windows GUI for the human. Ask them to confirm what it shows |
| [SM64 Lua Redux](https://github.com/mupen64/SM64LuaRedux) | TAS input helpers inside Mupen | The GitHub copy is archived. Its README points to the current home on Codeberg |
| [Mupen Lua API](https://mupen64.com/docs/mupen64/stable/9._Lua-Scripting) | Scripted memory reads, input and save states | Your main way to automate Mupen. Use the `api.lua` shipped with the installed version |

### Searching for inputs

| Tool | What it gives you | Notes for Claude Code |
|---|---|---|
| [sm64-tas-scripting](https://github.com/TylerKehne/sm64-tas-scripting) | C++23 framework with a multithreaded "scattershot" search over inputs | **Start here.** It already ships `CLAUDE.md`, `AGENTS.md` and `docs/tasing.md`. Read those before writing your own search |
| [Wafel](https://github.com/branpk/wafel) | Python and Rust API: step frames, save, load, read variables by their decomp names | Easiest for prototypes. Windows only. The README lists Python 3.7 to 3.9 for the bindings |
| [sm64_bruteforcers](https://github.com/FramePerfection/sm64_bruteforcers) | Small standalone searches built from decomp code | Good examples of narrow, fast searches. Early stage |
| [sm64-fst-brute-forcer](https://github.com/SpudY2K/sm64-fst-brute-forcer) | GPU search for one specific trick | Example of when a GPU rewrite is worth it |

### Proof on hardware

| Tool | What it gives you |
|---|---|
| [rcombs/tas-playback](https://github.com/rcombs/tas-playback) | Plays input files into a real N64 using Teensy or Flipper hardware |

### Knowledge sources

- [Ukikipedia](https://ukikipedia.net/wiki/Main_Page): expert SM64 mechanics. Start with [Cloning](https://ukikipedia.net/wiki/Cloning), [Object slot](https://ukikipedia.net/wiki/Object_Slot), Parallel Universe, Quarter Frames and the 1 Key TAS page.
- [TASVideos SM64 resources](https://tasvideos.org/GameResources/N64/SuperMario64): movement, BLJ types and parallel universes.
- [TASVideos submission notes for the 1 Key run](https://tasvideos.org/7161S): why each part of the current route exists.
- The SM64 TAS Discord: where ACE was announced. You cannot search it, so ask the human to.

---

## 5. Setup

Recommended machine: Windows with WSL2, because Mupen, STROOP and Wafel are Windows tools and the decomp builds on Linux. Use a personal machine or a VM, since tools that attach to other processes can trigger security software.

**The human must supply** a ROM dumped from a cartridge they own. Never download one, link to one or commit one.

```bash
# In WSL
sudo apt install -y binutils-mips-linux-gnu build-essential git pkgconf python3 gdb-multiarch
git init sm64-research && cd sm64-research
mkdir -p roms external research verify search runs scripts .claude/skills .claude/agents .claude/hooks
printf 'roms/\nexternal/\n*.z64\n*.n64\n*.v64\n*.dll\n*.so\n*.st\n*.sra\n*.eep\n' > .gitignore

git clone https://github.com/n64decomp/sm64.git external/sm64
git clone https://github.com/TylerKehne/sm64-tas-scripting.git external/sm64-tas-scripting

# Human: place dumps at roms/baserom.us.z64 and roms/baserom.jp.z64, then:
sha1sum roms/*.z64
cp roms/baserom.*.z64 external/sm64/
make -C external/sm64 VERSION=us -j4
make -C external/sm64 VERSION=jp -j4
```

The hashes must match these, from the decomp README:

| Version | SHA-1 |
|---|---|
| JP | `8a20a5c83d6ceb0f0506cfc9fa20d8f438cafe51` |
| US | `9bef1128717f958171a4afac3ed78ee2bb4e86ce` |
| EU | `4ac5721683d0e0b6bbb561b58a71740845dceea9` |
| Shindou | `3f319ae697533a255a1003d09202379d78d5a2e0` |

**Keep JP and US results separate.** Addresses, text length and some bugs differ. Shindou removes the backwards long jump (BLJ), so it is rarely useful for speed.

**Do not start searching until all four checks pass:**

1. Both ROMs rebuild with matching hashes.
2. The published 1 Key `.m64` plays to the credits in Mupen, and you have logged its frame count.
3. A script can start the emulator, play an input file, dump chosen variables per frame and exit without human clicks. If this is not possible in Mupen, try the BizHawk command line, then report the blocker.
4. The same input segment gives the same Mario position in libsm64 and in the emulator.

### Prototype search loop

This uses only calls shown in the Wafel README. It has not been run, so confirm the names against your installed version.

```python
import random
import wafel

game = wafel.Game("libsm64/sm64_us.dll")   # unlocked from your own ROM

def play(inputs):
    """Apply (buttons, stick_x, stick_y) for each frame."""
    for buttons, sx, sy in inputs:
        game.write("gControllerPads[0].button", buttons)
        game.write("gControllerPads[0].stick_x", sx)
        game.write("gControllerPads[0].stick_y", sy)
        game.advance()

def search(start, seed_inputs, score, tries=10_000, rng_seed=1):
    rng = random.Random(rng_seed)          # fixed seed: results must be repeatable
    best, best_score = list(seed_inputs), float("-inf")
    for _ in range(tries):
        trial = list(best)
        i = rng.randrange(len(trial))
        b, _, _ = trial[i]
        trial[i] = (b, rng.randint(-128, 127), rng.randint(-128, 127))
        game.load_state(start)
        play(trial)
        s = score(game)                    # e.g. minus distance to a target
        if s > best_score:
            best, best_score = trial, s
    return best, best_score
```

Writing to `gControllerPads` is how libsm64 receives input. Writing to anything else makes the result research-only.

---

## 6. Where to look for bugs

File and field names below come from the SM64 decomp. Confirm each one in your checkout before building on it.

| Weakness | Where | Known example | Questions to ask |
|---|---|---|---|
| **Stale object pointers** | `src/game/interaction.c`, `spawn_object.c`, `object_list_processor.c`. Mario's `heldObj`, `usedObj`, `interactObj`, `riddenObj` | [Cloning](https://ukikipedia.net/wiki/Cloning): Mario keeps holding a slot after its object unloads, and a new object loads into it | Which writes still happen through the stale pointer? Which object can fill the slot? Which fields get overwritten? |
| **Behavior script interpreter** | `src/engine/behavior_script.c`. Object fields `curBhvCommand`, `bhvStack`, `bhvStackIndex` | It runs native functions from script data, which makes it a natural control-flow target | Can any normal write change a script pointer or stack index? |
| **Other script interpreters** | `src/engine/level_script.c`, `geo_layout.c`, `graph_node.c` | Similar design: data that selects functions | Can the level or geometry state be left half-loaded? |
| **Fixed-size pools and arrays** | Object pool (240 slots), surface pools in `src/engine/surface_load.c`, per-object collision lists | Filling every object slot crashes the game | Which limits are unchecked? What sits right after each array in the `.map` file? |
| **Number conversion** | `src/engine/surface_collision.c`, `src/game/mario_step.c` | Parallel universes: float positions cast to signed 16-bit | Which other casts have no range check? What happens with NaN or infinity? |
| **Missing speed limits** | `src/game/mario.c`, `mario_actions_*.c` | BLJ: negative speed has no cap | Which other actions scale speed without a clamp? |
| **Quarter-step gaps** | `src/game/mario_step.c` | Wall and ceiling clips between the four movement steps | Which checks run once per frame instead of four times? |
| **Warps and transitions** | `src/game/level_update.c`, `area.c` | Death-barrier exits that keep Mario's speed | Can two warps queue? Can an action survive a warp it should not? |
| **Save and progress flags** | `src/game/save_file.c` | Key and star door checks | Which checks run only once, or trust a cached value? |

**Comparable finds in other N64 games:**

- *Ocarina of Time*: [stale reference manipulation](https://www.zsr.gg/oot/srm/srm-overview). Link carries an unloaded object and keeps writing position data into whatever replaced it. This grew from editing object data, to redirecting function pointers, to full ACE. SM64 cloning starts from a similar condition.
- *Paper Mario*: [a particle table overflow](https://www.youtube.com/watch?v=bxaxWOPOfec) overwrites instructions, and controller input is then executed as code.

### What an ACE chain needs

Work through these in order. If one has no answer, the chain is not ready.

1. **Corruption:** an input-driven write to memory it should not reach.
2. **Control:** which bytes can the player choose, and how precisely? Mario's position, angle, speed and raw controller data are the usual sources.
3. **Redirect:** a function pointer, script pointer or return address that the write can reach.
4. **Landing:** where execution goes. **Prefer existing game code over injected code.** Triggering the ending through a function the game already has needs far less control.
5. **Survival:** the game keeps running long enough to reach the credits.

N64-specific traps:

- Instructions must be 4-byte aligned, and every branch or jump has a delay slot.
- The CPU has a 16 KB instruction cache and an 8 KB data cache. Bytes just written as data may not be what the CPU fetches as code. An emulator without cache modeling can show ACE that fails on console.
- `0x80000000` addresses are cached and `0xA0000000` addresses are not. The same RAM is visible through both.
- Uninitialized RAM differs between consoles, power cycles and emulators. Never depend on it.

---

## 7. Research method

### Evidence levels

Label every claim. Never round up.

| Level | Meaning |
|---|---|
| **L0** | Idea only |
| **L1** | Supported by reading the source or assembly, with file and line |
| **L2** | Reproduced from a forced state (memory edits used) |
| **L3** | Reproduced by input alone, from a state that input alone can reach |
| **L4** | Full input file from power-on, unmodified ROM, one emulator |
| **L5** | Same file, or a faithful conversion, works on a second emulator core. For ACE, one of them must model CPU caches |
| **L6** | Works on a real console. Record successes out of attempts |

Say "found" only at L3 or above. Say "faster run" only at L4 or above. Say "works on the real game" only at L6.

### The loop

1. **Check prior art.** Search the knowledge sources in section 4. Most ideas are already known. Record what you found.
2. **Write the hypothesis** using the template below, including what would disprove it.
3. **Read the code** and trace every step from input to effect. Reach L1.
4. **Run the cheapest test that could kill the idea.** Forcing the state is fine here.
5. **Search for inputs** that reach the state legitimately. Reach L3.
6. **Price it.** Setup time plus execution time, against the baseline segment it replaces.
7. **Have a separate agent try to refute it** before telling the human.
8. **Log the result, including failures.** A documented dead end is useful output.

**Stop and report when** the idea is disproved, the best case saves no time, or the search budget written in the hypothesis is spent. Do not extend a search quietly.

### Hypothesis file: `research/H-0001-short-name.md`

```markdown
---
id: H-0001
title:
level: L0
version: us | jp
status: open | dead | confirmed
time_saved_estimate: unknown
---
## Claim
One sentence: input X in state Y causes effect Z.
## Prior art
Links checked and what they say.
## Code path
file:line for each step.
## Disproved if
## Search budget
Maximum frames or hours before stopping.
## Experiments
| Date | Engine and version | Command | Seed | Result |
|---|---|---|---|---|
## Conclusion
```

### Mistakes to avoid

- Reporting a libsm64 crash or memory effect as a game bug.
- Testing with a forced state, then forgetting to prove it can be reached.
- Saying a trick saves time without including its setup cost.
- Building with `NON_MATCHING=1`, which avoids the undefined behavior you may be hunting.
- Inventing addresses, frame counts or trick names. If it is not in a file, log or link, say so.

---

## 8. SM64 starting backlog

Ranked by expected value. Items 3 to 8 are hypotheses, not known results.

| # | Task | Why | Done when |
|---|---|---|---|
| 1 | Replay the 1 Key TAS and split it into timed segments | Every later claim needs a baseline | Segment table with frame counts |
| 2 | Read the ACE write-up and reproduce the proof of concept | It is the largest known time save | Root cause written up in `research/` with code lines, and the redirect seen in a debugger |
| 3 | Remove the hacked save | This is what keeps the ACE run from counting | Fastest legitimate route to the required star state, with total time against 4:16 to 4:19 |
| 4 | Question the star requirement | If the star only changes which objects load or in what order, something else may give the same layout sooner | List of what that star flag changes in the course, with code lines |
| 5 | Find earlier stale-pointer setups | Castle Grounds, the castle interior and the first courses are cheapest to reach | Table of every object Mario can hold or ride there, how each can unload, and what can take its slot |
| 6 | Shrink the payload | Less control needed means a shorter, more reliable setup | Shortest call or write that reaches the credits from existing code |
| 7 | Explain the console failures | Cache state and uninitialized memory are the first suspects | Cause identified, and a setup that avoids it |
| 8 | Improve non-ACE segments with scattershot | A fallback that still beats the record if ACE stalls | Any 1 Key segment that is faster and still syncs with the rest |

Do 1 and 2 first. Then run 3 and 5 in parallel, since either one could produce the fastest legitimate run.

---

## 9. Extending to other N64 games

Choose games with a finished or advanced decomp, since source access is what makes this approach work. Track progress at [decomp.dev](https://decomp.dev/).

| Game | Decomp | Head start |
|---|---|---|
| Ocarina of Time | [zeldaret/oot](https://github.com/zeldaret/oot) | ACE and stale references are very well documented. Best place to learn the pattern |
| Majora's Mask | [zeldaret/mm](https://github.com/zeldaret/mm) | Similar engine, with [its own SRM guide](https://www.zeldaspeedruns.com/mm/srm/srm-primer) |
| Paper Mario | [pmret/papermario](https://github.com/pmret/papermario) | Known ACE through particle overflow |

For each new game: confirm the decomp builds a matching ROM, get a scriptable emulator loop working, replay the best TAS as a baseline, fill in the section 6 table for that engine, then start the loop in section 7. libsm64, Wafel, STROOP and SM64 Lua Redux work only for SM64. Ghidra, BizHawk, ares and the method carry over.

---

## 10. Claude Code configuration

Create these files. Skills load only when needed, so keep each one short and put detail in supporting files. Reference: [skills](https://code.claude.com/docs/en/skills), [subagents](https://code.claude.com/docs/en/sub-agents), [hooks](https://code.claude.com/docs/en/hooks-guide).

| Skill | Use it to |
|---|---|
| `prior-art` | Check whether an idea is already known |
| `decomp-audit` | Hunt one bug class in the source |
| `input-search` | Find inputs that reach a target state |
| `ace-chain` | Turn a corruption bug into control of execution |
| `verify-run` | Prove a run is legitimate |

### `.claude/skills/prior-art/SKILL.md`

```markdown
---
name: prior-art
description: Check whether an N64 glitch, route or exploit idea is already known. Use before opening any new hypothesis or claiming a discovery.
---
1. Restate the idea as input, state and effect. List likely community names for it.
2. Search research/ first, then Ukikipedia, TASVideos (game resources, submission notes, forum) and the web.
3. Report: known, partly known, or no match found. Link every source.
4. "No match found" is not proof of novelty. Say where you could not look, such as Discord, and give the human a one-line question to ask there.
```

### `.claude/skills/decomp-audit/SKILL.md`

```markdown
---
name: decomp-audit
description: Audit N64 decomp source for one class of exploitable bug, such as stale pointers, unchecked indexes, bad casts or missing clamps. Use when looking for new glitch candidates in code.
argument-hint: [bug-class] [file-or-subsystem]
---
Audit for: $ARGUMENTS
1. Take one bug class and one subsystem at a time.
2. List every candidate site as file:line. Do not filter yet.
3. For each site, record what the player controls, what guards exist, and which game states reach it.
4. Drop sites that input cannot reach. Say why for each.
5. For survivors, read the matching build's assembly and the .map file. Record what is next to the affected memory.
6. Output a table: site, player control, effect, reachability, cheapest test. Open an L1 hypothesis for the top three at most.
```

### `.claude/skills/input-search/SKILL.md`

```markdown
---
name: input-search
description: Search for controller inputs that reach a target game state using libsm64, Wafel or sm64-tas-scripting. Use for movement, positioning, RNG or timing problems. Not for memory corruption.
---
1. Confirm this is a physics or logic question. If it depends on memory layout, stop and use an emulator.
2. Define the start state, the target, a score that improves gradually, and the budget from the hypothesis file.
3. Read external/sm64-tas-scripting/docs/tasing.md and reuse an existing script if one fits.
4. Run a small test first and measure frames per second. Estimate the full cost before launching.
5. Fix the random seed. Log command, commit, seed, best score and output path.
6. Replay the best result in the emulator. If it differs, report a desync, not a success.
7. Flag inputs a human could not perform, including stick values outside a real controller's range.
```

### `.claude/skills/ace-chain/SKILL.md`

```markdown
---
name: ace-chain
description: Develop a controller-input memory corruption bug in an N64 game into control of execution and an ending warp. Use only after a corruption primitive has reached L2 or higher.
---
Work in an emulator, never in libsm64.
1. Describe the write: address range, size, value source, timing, repeatability.
2. List reachable targets from the .map file and a live RAM dump: function pointers, script pointers, return addresses.
3. Prefer jumping to existing game code. List functions that lead to the ending and the state each one needs.
4. Record registers and stack at the redirect with GDB.
5. Check alignment, delay slots, instruction cache state and uninitialized memory. State how each is handled.
6. Test 20 or more times with varied timing. Report successes out of attempts.
7. Replace every forced value with input, one at a time. Update the evidence level after each.
```

### `.claude/skills/verify-run/SKILL.md`

```markdown
---
name: verify-run
description: Verify that an N64 speedrun input file is legitimate and measure its time. Use before reporting any run or time save.
argument-hint: [input-file]
---
Verify: $ARGUMENTS
1. Check the ROM SHA-1 against the known list.
2. Start from power-on with empty save data. If the run needs a save, play the verification movie that creates it first.
3. Play the file with scripts from verify/ only. They may read memory but never write it or load states.
4. Confirm the ending is reached. Save a screenshot, the final variables and the frame count.
5. Repeat three times, then repeat on a second emulator core.
6. Report the time, timing method, difference from baseline, evidence level, and anything not tested.
```

### `.claude/agents/skeptic.md`

```markdown
---
name: skeptic
description: Tries to disprove a glitch, exploit or time-save claim. Use before any result is reported to the human.
tools: Read, Grep, Glob, Bash
---
Assume the claim is wrong and find out why. You did not do the original work, so read the hypothesis file, code and logs yourself.
Check for: forced state never replaced by input, libsm64-only effects, emulator inaccuracy, wrong ROM version, setup time left out, mismatched timing methods, unlogged seeds, and existing prior art.
Rerun the key command. Return one verdict: refuted, unproven, or stands. Give the evidence and the highest level it supports.
```

### `.claude/hooks/guard.py`

This blocks edits to ROMs, blocks adding ROMs to git, and blocks memory writes or state loads in verification scripts. It is a safety net, not a full sandbox.

```python
#!/usr/bin/env python3
"""PreToolUse guard. Exit 2 blocks the call and shows the reason to Claude."""
import json
import re
import sys

ROM = re.compile(r"(^|/)roms/|\.(z64|n64|v64)\b", re.I)
CHEAT = re.compile(
    r"memory\.write|mainmemory\.write|savestate\.load|game\.load_state"
    r"|game\.write\((?!\s*[\"']gControllerPads)", re.I)

def block(reason):
    print(f"Blocked: {reason}", file=sys.stderr)
    sys.exit(2)

try:
    event = json.load(sys.stdin)
except ValueError:
    block("hook input was not valid JSON")

tool = event.get("tool_name", "")
args = event.get("tool_input", {})

if tool in ("Edit", "Write"):
    path = args.get("file_path", "").replace("\\", "/")
    text = args.get("content") or args.get("new_string") or ""
    if ROM.search(path):
        block("ROM files are read-only.")
    if re.search(r"(^|/)verify/", path) and CHEAT.search(text):
        block("verify/ scripts may not write memory or load states.")
elif tool == "Bash":
    cmd = args.get("command", "")
    if re.search(r"\bgit\s+add\b", cmd) and (ROM.search(cmd) or re.search(r"\s(-f|--force)\b", cmd)):
        block("never add ROMs, or force-add ignored files, to git.")

sys.exit(0)
```

### `.claude/settings.json`

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Edit|Write|Bash",
        "hooks": [
          {
            "type": "command",
            "command": "python3 \"$CLAUDE_PROJECT_DIR\"/.claude/hooks/guard.py"
          }
        ]
      }
    ]
  }
}
```

### Working habits

- Write long searches as programs that log to `runs/` and can resume. Launch them in the background and read the summary, not the raw output.
- Use subagents for wide reading, such as one subsystem each during an audit. Keep the main session for decisions.
- Commit after every experiment, with the hypothesis ID in the message.
- Update `research/INDEX.md` at the end of each session: open hypotheses, dead ends, next step.

---

## 11. First prompt to paste

```text
Read n64-speedrun-research-claude-code.md in full. Then:
1. Write a CLAUDE.md under 60 lines with the rules from sections 1, 3 and 7, and a pointer to this guide for the rest. Create the skills, the skeptic agent, the guard hook and settings from section 10. Test that the hook blocks a write to roms/.
2. Check section 2 for anything newer than 2026-12-25, especially a clean-save ACE run. Read the ACE write-up PDF. If you can't open it, ask me to download it.
3. Work through the setup in section 5 and tell me exactly which files or installs you need from me.
4. When all four setup checks pass, do backlog items 1 and 2 only. Then stop and show me the baseline segment table, the ACE root cause with code lines, and your three best next hypotheses with evidence levels.
Do not claim a discovery without running prior-art and the skeptic agent first.
```

---

## 12. Publishing and conduct

- **Credit people.** SM64 routes are the work of many contributors. Name the source of every trick you build on.
- **Say how AI was used.** The community asked about this straight away when SM64 ACE was announced.
- **The human posts, not you.** Prepare the input file, ROM version and hash, emulator version and settings, timing method, evidence level and known problems.
- **Label TAS runs as TAS.** Never submit or describe one as human play.

---

## Appendix: the prompt that started the project

This guide was attached to a fresh Claude Code session together with the message below. The 3:04 door-skip run and the
1:27 "straight to The End" run both grew from this one prompt. (The local file path in the original has been shortened to
just the filename here.)

> @"n64-speedrun-research-claude-code.md" You're being given all access necessary to complete this task. Review the .md and begin with installing everything necessary to complete the task. The plan is to create a tool assisted speedrun that will complete super mario 64 as quickly as possible within the bounds of the game. You have ROM in the workspace that is legally dumped from cartridge. If you have questions or issues please notify the user. Your immediate goal is to first get all tools and applications necessary to complete this task, along with building skills that will help other agents do the work. Then begin hiring agents to begin reviewing the application and start to effectively review and find ways to actually complete the goal. Any findings should be output as .md files and if a method is found we will need a proof of concept some type of tool assisted speedrun that shows the work
