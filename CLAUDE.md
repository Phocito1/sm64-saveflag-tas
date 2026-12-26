# SM64 speedrun exploit research

Goal: an input file that starts at power-on, reaches the ending on an unmodified US ROM, and beats the
published TAS (4:18.983) by the same timing method.
Current state of the work: `research/INDEX.md`. Read it first.

## Rules
- A final run uses controller input only. ACE and memory corruption are fine when input causes them.
- Research only: save states, RAM writes, cheats, modified ROMs or saves. Say so whenever they were used.
- Discard behavior that exists only because an emulator is wrong.
- Keep US and JP results separate. We only have US (SHA-1 9bef1128717f958171a4afac3ed78ee2bb4e86ce).
- Never download, commit or link a ROM. `roms/` and `SM64.z64` are read-only.
- Always state the timing method. Logic runs at 30 fps, video at about 60.

## Engines
- Movement, collision, RNG: libsm64 / sm64-tas-scripting. Never for memory corruption.
- Building and replaying `.m64`: Mupen64-rr-lua. It does NOT emulate RSP DMEM wrap or the SP DMA length
  format, so it cannot show the audio ACE.
- RSP, audio, caches, ACE: ares (or BizHawk's Ares64 core).
- Final proof: a real console.

## Evidence levels: label every claim, never round up
- L0 idea. L1 supported by source with file:line. L2 reproduced from a forced state.
- L3 reproduced by input alone from an input-reachable state.
- L4 full input file from power-on, unmodified ROM, one emulator.
- L5 same on a second core (for ACE, one must model caches). L6 real console, successes out of attempts.
- "Found" needs L3. "Faster run" needs L4. "Works on the real game" needs L6.

## Method
1. Prior art, then a hypothesis file in `research/` (template: `research/TEMPLATE.md`) with a disproof
   condition and a search budget. Then code trace, cheapest killing test, input search, price it.
2. Run the `skeptic` agent before reporting any discovery. Log failures too.
3. Stop when the idea is disproved, saves no time, or the budget is spent.
4. Never invent addresses, frame counts or trick names. Cite a file, log or link.
5. Build without `NON_MATCHING=1`.
6. Searches: fixed seed, log to `runs/`, resumable, run in the background.

## Layout
`research/` findings, `scripts/` tooling, `search/` input searches,
`verify/` read-only verification scripts, `runs/` logs and movies, `external/` third-party tools (untracked).
