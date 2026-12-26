---
name: input-search
description: Search for controller inputs that reach a target game state using libsm64, Wafel, sm64-tas-scripting or a scripted emulator. Use for movement, positioning, RNG or timing problems. Not for memory corruption in libsm64.
---
1. Confirm this is a physics or logic question. If it depends on memory layout, stop and use an emulator.
2. Define the start state, the target, a score that improves gradually, and the budget from the hypothesis file.
3. Read external/sm64-tas-scripting/docs/tasing.md and reuse an existing script if one fits.
4. Run a small test first and measure frames per second. Estimate the full cost before launching.
5. Fix the random seed. Log command, commit, seed, best score and output path.
6. Replay the best result in the emulator. If it differs, report a desync, not a success.
7. Flag inputs a human could not perform, including stick values outside a real controller's range.
