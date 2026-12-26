# The glitch in the older 3:04 run (v3), in detail

Moved here from SUMMARY.md on 2026-12-26. That run depends on an emulator error, but its write shows the other kind of hit: junk calculated from pixels.

These numbers belong to **the 3:04 run** (`runs/final/saveflag_run_v3_checked.json`, video `runs/video/saveflag_run_v3.mp4`). They will be measured again for the final run, because almost all of them change when the inputs change.
Source: the run played from power-on with memory writes blocked, and logged ([glitch_trace.py](../scripts/glitch_trace.py), [glitch_deep.py](../scripts/glitch_deep.py), results in `runs/glitch/`). Level L4, one emulator setup. Three agents then tried to disprove this section, and their corrections are included.

**How to find a moment in the video.** Every picture shows a frame number and a clock. The frame number is exact, and the clock is the frame number divided by 59.826. The tables use both. The time bar of the video player runs **about 0.2 seconds behind**: frame 5011 is clock 1:23.76 and player time 1:23.55. Trust the number on the picture.
Step through single frames around it. **Nothing on screen marks the moment:** the flags change while Mario is already out of view. The result shows about 3 seconds later on the castle grounds: Mario has lost his cap, and the water in the moat is low.

### The most important frames
| Frame | Clock | What happens |
|---|---|---|
| 804 | 0:13.44 | Castle grounds load. Headset sound was chosen in the menu before this |
| 4209 | 1:10.35 | Vanish Cap level loads |
| 4865 | 1:21.32 | Backward long jumps on the elevator are under way, speed -45 |
| 4963 | 1:22.96 | Speed reaches its peak, -674,930 units per game frame (two video frames). Normal running speed is about 32 |
| 4985 to 5007 | 1:23.32 to 1:23.69 | Five C-down presses (frames 4985, 4989, 4993, 5003, 5007). They do not steer Mario. Their sounds change the length of the sound command list |
| 5000 | 1:23.58 | Mario is at x = 525,512, about 8 level copies away. For the sound code he is still straight ahead: 717 units left of the camera's centre line |
| 5007 | 1:23.69 | He leaves the ground: 28,955 units to the left. Still in range |
| **5009** | **1:23.73** | **B is pressed: dive.** He is now 86,222 units to the left. The limit is 79,200. **This is the only game frame out of range** |
| 5010 | 1:23.74 | Two notes (slots 2 and 14 of the sound engine) carry the bad pan value |
| **5011** | **1:23.76** | **The sound chip derails and writes 32 junk bytes over the save data.** A last C-down press in this frame keeps the game alive two frames later |
| 5012 | 1:23.78 | The next sound task derails too: 32 bytes over a cap texture |
| 5013 | 1:23.79 | The third does the same: 32 bytes over a dialog text. From 5014 on the sound tasks are normal |
| 5171 | 1:26.43 | Castle grounds again, with low water in the moat |
| 5998 | 1:40.26 | Castle lobby loads |
| 6445 | 1:47.73 | Castle upstairs loads. **The corrupted flag has opened the door** |
| 11018 | 3:04.17 | Last input |

### Which memory is overwritten
One write from the sound chip, 32 bytes, during frame 5011, at 0x802076F0 to 0x8020770F. All values are hexadecimal.

| Address | What it is | Before | After |
|---|---|---|---|
| 0x802076F0 | end of the graphics task's yield buffer (`gGfxSPTaskYieldBuffer`), not save data | 000009E0 | 00000029 |
| 0x802076F4 | same | 3FFE0000 | 9C13F280 |
| 0x802076F8 | same | 05A07A63 | 943F0007 |
| 0x802076FC | same | 00030000 | 00000000 |
| 0x80207700 | save file A: level and area of a lost cap, first cap coordinate | 00000000 | 00000000 |
| 0x80207704 | save file A: other two cap coordinates | 00000000 | 299C13F2 |
| **0x80207708** | **save file A: the flags** | **00000000** | **80DEB6B2** |
| 0x8020770C | save file A: stars of the first four courses | 00000000 | 00000000 |

Only the flags matter: the door bit and the moat bit. The star count stays 0. The bits that the junk sets in 80DEB6B2 (names from `save_file.h:82-107`):

| Bit | Meaning | Used by the run? |
|---|---|---|
| 0x00000080 | upstairs door unlocked | **yes, this opens the way** |
| 0x00000020 | second key owned | no. It would also open the way, because Mario would unlock the door himself, but about 5 seconds slower and with new input after it |
| 0x00000010 | first key owned | no |
| 0x00000200 | moat drained | **yes: the water level drops, and our input climbs out of the shallow moat.** With a full moat this input never reaches the castle, so it would need another route |
| 0x00000002 | wing cap switch pressed | no |
| 0x00000400, 0x00001000, 0x00002000 | doors of the Secret Slide, Cool Cool Mountain and Jolly Roger Bay unlocked | no |
| 0x00008000, 0x00100000 | Bowser in the Fire Sea door and 50 star door unlocked | no |
| 0x00020000, 0x00040000, 0x00080000 | cap stolen by Klepto, by Ukiki, by the blizzard snowman | not needed, but visible: Mario has no cap from the castle grounds to the end |
| 0x00400000, 0x00800000, 0x80000000 | no name in the source | no |

We tested this by forcing other flags (research only, L2): with just the door and moat bits the run ends on the same frame, and without either one it fails.
The door check is in `src/game/interaction.c:910-922`. The basement door bit (0x40) and "file exists" (0x01) are not set. The write is to working memory, not to the save chip.

**Two side writes**, 32 bytes each. They hit things that this run never shows, so we expect no effect, and we saw none.

| Frame | Address | What is there |
|---|---|---|
| 5012 | 0x800D5248 | metal wing texture of the winged metal cap (segment 3, offset 0x21298) |
| 5013 | 0x80072100 | part of the Whomp King's speech, dialog 114: "We build your houses, your castles." (segment 2, offset 0xD180) |

### Step by step
**1. The pan value goes below zero.** The game works out how far left or right a sound is with `pan = 0.5 + x / (6 * z)` (`src/audio/external.c:1200`). It limits z to 22,000 but forgets to limit x. The source even has a bug comment there.
With x = -86,222 the pan is -0.153. Allowed is 0 to 1.

**2. A table is read outside its limits.** In headset mode, pan times 10 is used as an index into a table of 10 entries at 0x80333DE0 (`src/audio/synthesis.c:1442-1449`). Too high is checked, too low is not. The index is **-1**, and its mirror is 9 + 1 = **10**.

| Read | Address | Value | What it really is | A normal value |
|---|---|---|---|---|
| left ear, index -1 | 0x80333DDE | 0x3C50 | low half of a pointer | 0 to 0x40 |
| right ear, index 10 | 0x80333DF4 | 0x3F80 | first half of the decimal number 1.0 in the next table | 0 to 0x40 |

These are meant to be tiny delays, in bytes. Because of them the sound "arrives later" at one ear.

**3. The sound chip wipes its own memory.** For a new note the game sends the command "clear 0x3F80 bytes" (`synthesis.c:1397`, command `02000200 00003F80` at 0x1D0BD0). The chip has only 0x1000 bytes of data memory. The clear loop has no check (`rsp/audio.s:311-339`), so it wraps around and sets **all of it** to zero.

**4. All later commands do nothing.** The list of command handlers was in that memory. Every handler address is now 0, so each command jumps to what is left of the start-up code at address 0. That runs into the beginning of the sound program, which loads the next piece of the list and tries again. 621 of the 840 commands are lost this way.

**5. At the end of the list the chip reads far too much.** The list ends at 0x1D1F40 with 0 bytes left. The code asks for "bytes left minus 1" (`audio.s:259-278`), which is -1, and the chip takes that as the largest possible copy: 256 rows of 0x1000 bytes, with gaps of 0xFF8 bytes. Each row overwrites the one before, so only the last one stays:

> address of the last row = end of the list + 0x1FD808 = 0x1D1F40 + 0x1FD808 = **0x3CF748**

**6. That address is inside the picture.** It lies in the second of the three screen buffers (0x3B5000), line 169, 100 pixels from the left. 4096 bytes of picture, lines 169 to 175, are now the chip's whole data memory. All 4096 bytes match.

**7. Pixels are run as a command.** Four dark grey pixels, `5AD7 5AD7 5A95 5AD7`, are the next command. Its number picks a handler address from another pixel (line 174, x 198): 0x2947. The chip keeps the low 12 bits, 0x947.
That is **in the middle of the resampling routine** (`cmd_RESAMPLE`, near `audio.s:976`), and not a multiple of 4. The part that would have set the save address is skipped.

**8. The routine runs on picture data.** It does 205 rounds instead of the usual 17 or fewer. Its output covers 3,280 of the 4,096 bytes, also the place where its own save address is kept (0xFD0). There the output is `662076F0`. The chip uses only the low 24 bits: **0x2076F0**, 16 bytes before the save data.

**9. It saves its state there** (`audio.s:1097-1100`): 32 bytes from 0xF90. The four bytes that land on the flags, `80DEB6B2`, are also output of the resampling routine, picked up from 0x1A4 (`audio.s:1093-1095`).
So both the **address** and the **value** are calculated from pixels and from what earlier sounds left in the chip.

**10. The task ends normally.** "Bytes left" is now negative, which counts as finished, so the chip stops as usual. The game goes on, and in our emulator the main processor sees the new flags in the same frame.

**The next two tasks** start to go wrong in another way. The two notes remember the bad delay 0x3F80, so the game asks for that many bytes of old sound (`synthesis.c:1386-1388`). The chip turns this into 4 rows of 0xF80 bytes, and the last row stays in its memory, over the handler list.
Then they end like the first one: huge copy, pixels as a command, a jump into the resampling routine, and a 32 byte write. Those are the two side writes.
In the second run the chip also took two sound samples as a list address and size, and read through memory that does not exist. That was the 70 second pause ([S-04](S-04-after-write.md)). In the 3:04 run both tasks end in time.

