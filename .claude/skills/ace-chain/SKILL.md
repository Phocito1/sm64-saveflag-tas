---
name: ace-chain
description: Develop a controller-input memory corruption bug in an N64 game into control of execution and an ending warp. Use only after a corruption primitive has reached L2 or higher.
---
Work in an emulator that models the RSP and caches (ares), never in libsm64 or Mupen64-rr-lua.
1. Describe the write: address range, size, value source, timing, repeatability.
2. List reachable targets from the .map file and a live RAM dump: function pointers, script pointers, return addresses.
3. Prefer jumping to existing game code. List functions that lead to the ending and the state each one needs.
4. Record registers and stack at the redirect with GDB.
5. Check alignment, delay slots, instruction cache state and uninitialized memory. State how each is handled.
6. Test 20 or more times with varied timing. Report successes out of attempts.
7. Replace every forced value with input, one at a time. Update the evidence level after each.
