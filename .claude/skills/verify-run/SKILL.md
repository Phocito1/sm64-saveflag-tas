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
