# Prior art

Searched 2026-12-25. **[P]** primary: author's own text, record page, source code or movie. **[S]** secondhand: someone repeating it.
**[X]** seen only as a search engine extract, because the page refuses automated reading. Treat X as a lead, not a fact.
Nothing below proves that something does not exist. "Not found" means not found in the places listed at the end.

## (a) Audio / RSP code execution in SM64
- [P] StevenNL2000's write-up (PDF, November 2026, not included here): headset mode + bad pan + RSP overrun. Says "This is not a proof of concept".
  Expected to work on JP and US, not on later versions. Mupen64-rr-lua does not emulate it correctly.
- [S] [Forum post](https://forum.tfreedom.org/t/arbitrary-code-execution-in-super-mario-64/1675), 2026-11-29: about 30 attempts and 3
  successes on a stream of 2026-11-28 (the same post also says 1 in 8). Full setup about 2:30. A later reply says it needed a hacked
  save state, the CCM penguin race star and no other CCM star, and that a vanilla cartridge looked "a little more possible".
- [S] [Niconico repost](https://www.nicovideo.jp/watch/sm47105289): "keyless" proof of concept credits warp, 2:19.88. The uploader's text
  ([metadata](https://ext.nicovideo.jp/api/getthumbinfo/sm47105289)) credits rcombs and StevenNL2000, says it depends on modified save files and is not
  consistent on real hardware. Timing method not stated.
- [P, title only] rcombs streamed "PROOF OF CONCEPT - TAS Console Verification" on Nov 28
  ([stream list](https://www.twitchmetrics.net/c/40554271-rcombs/streams)). A re-upload is titled as a console verification of the credits warp
  ([video](https://www.youtube.com/watch?v=OWIAibkix1Y)); its description could not be read.
- [S] [Pace Pals, 2026-12-05](https://pacepals.gg/2026/12/05/this-week-in-speedrunning-console-ace-ai-tas-drama-and-a-marathon-weekend/): shown on console hardware
  from a "hacked savestate", success rate far from practical. Its source is a subreddit, not the authors. This is the newest item found.
- **Consoles and emulators:** a real N64 is supported by the stream title and two secondhand reports. No source names the console model, region,
  flash cart or emulator.
- **Hacked save or hacked save state?** Sources disagree. It matters: a save can be made by legitimate play, a save state cannot.
- **Why the penguin race star:** no source read gives the reason. Any explanation would be a guess.
- **Clean-save run or plan:** none found after the 2026-11-29 reply.

## (b) Other SM64 memory corruption or code execution
- **Stale model in VCUtM (US).** [P] `include/model_ids.h:210` marks model 0x37 in VCUtM as a bug: four elevator spawners use it and the level
  never loads it. The model table keeps the pointer from the previous level (`level_script.c:313-317` frees the pool, only `:381`, `:393`, `:414` write the table).
  In Castle Grounds 0x37 is the castle flag. [S] [Super Mario Wiki](https://www.mariowiki.com/List_of_Super_Mario_64_glitches): turning the Lakitu camera left while the screen is
  black on entry can draw it, "runs arbitrary code" and crashes, North American version only. No attempt to control it was found.
- **Sound mode out of bounds.** [P] [cturt](https://cturt.github.io/shogihax.html): a save with a too large sound mode makes file select write out of bounds. Used to
  disable some title code, not turned into an exploit. Needs an edited save.
- **Erasing file "-1".** [S] [Super Mario Wiki](https://www.mariowiki.com/List_of_Super_Mario_64_glitches): Copy, empty file, Check Score, empty file, Erase, Yes gives an address
  error by input alone. [P] the index starts at -1 (`file_select.c:96`) and is used at `:2381-2385`. [X] A TASVideos thread says no useful array sits before the one used.
- **Teleporter wrong warp.** [X] [Ukikipedia](https://ukikipedia.net/wiki/Teleporter_wrong_warp): a leftover register becomes the warp node, and 0xF8 or more starts the credits. Virtual Console
  only (PAL and Shindou); a console crashes. Reported blocker: Mario is out of bounds and dies first. Useful background for H-0003.
- **Cloning** and object slot overflow: known, end in a hang or wrong objects ([wiki](https://www.mariowiki.com/List_of_Super_Mario_64_glitches)) [S]. No code execution from it was found.
- In 2020 TASVideos posters thought SM64 code execution was very unlikely ([topic](https://tasvideos.org/Forum/Posts/500912)) [P, opinion].

## (c) Any%, 1 Key and 0 star since 7161S (2021-07)
- [P] TASVideos still lists 4490M, 4:18.983, as its 1 Key run ([game page](https://tasvideos.org/246G)).
- **The best known run is faster than the published one.**
  - [P for title, X for times] rcombs, [console verification of a new 1 Key record by Crackhex and JoshDuMan](https://www.twitch.tv/videos/1534263895):
    4:14.85 and 4:14.84 on console (published run: 4:15.78 on console). Extract suggests 2022. No submission found.
  - [X] [Ukikipedia 1 Key](https://ukikipedia.net/wiki/1_Key) history: basement 3 + 4 frames (April 2022) and 2 (July 2022), basement SBLJ setup 2 (January 2023), moat route 1 and
    swimming 6 (March 2023), second floor and BitS entry about 22 to 23 (July 2023), BitFS 9 (May 2024), Bowser 3 3 (October 2025). The rows were garbled and the
    page's own record time (4:15.75) does not fit them. Rough sum 50 frames, 1.7 s if these are 30 fps game frames.
  - [P, unverified run] [User file "Newest 1 Key 2026"](https://tasvideos.org/UserFiles/Info/639135791295047195): JP, 15155 frames, 4:12.583 by Mupen count, "WIP 6 Final",
    uploaded 2026-05-05 by GamingZone149. No description, no console test, author not on the known team. Compare with about 4:16.4 for the published `.m64`, not with 4:18.983.
- [P] 0 star TAS file with the new BitS trick: US, 18020 frames, 5:00.333, 2025-06-19 ([list](https://tasvideos.org/userfiles/game/246)). Slower than 1 Key.
- [P] Human 0 star record 6:14.19 ([leaderboard mirror](https://supermario64.com/leaderboards), no date shown), own timing rules.
- [P] The 2026 120 star TAS uses the **US** ROM and the moat door skip, and reports that mono sound lags slightly less than stereo ([10598S](https://tasvideos.org/10598S)). Headset lag: not found.

**JP against US**
- [P] 7161S: JP has a shorter intro, US catches up in the Bowser texts and slightly in lag. For 1 Key JP is ahead by a fraction of a second, and movement is the same.
- [S, unsigned work in progress, Mupen] [Text comparison](https://docs.google.com/document/d/1Lr6DcgjOV02UOAiVvz4XTkyIQzYmls4LzgKbQ5SKOb8/pub): intro -132 VIs, VCUtM text +4, Bowser 2 +26 and +10, 50 star door +22,
  Bowser 3 +28 and +33. If minus means US is slower (my reading, the page does not say), the sum is -9 VIs, which agrees with 7161S.
- [P] The pan index read that crashes consoles in parallel universes is masked on US; the headset index is not (StevenNL2000's write-up).
- For the audio trigger alone US therefore looks like the better version, since the JP crash cannot come first (my conclusion from the write-up).

## (d) Building speed and reaching parallel universes early
- [P] Each long jump multiplies backward speed by 1.5 with no lower limit (`mario.c:870`). From -16 to one full step of 4 universes (2^18) takes 24 jumps in a row (arithmetic).
- [P] Castle Grounds: 7161S describes two BLJ spots, one across the lake giving "several thousand" speed, and the sandbar one now used, about 4 s faster. That is far
  below 2^18 = 262144.
- [S] [TASVideos resources](https://tasvideos.org/GameResources/N64/SuperMario64): the grounds have no good spot to reach parallel universe speed quickly. Pausing doubles the rate from 15 to 30 long jumps per second,
  on slopes, stairs and elevators only. Lobby BLJs use low invisible walls. Page is undated and collected by users.
- [P] The published run gets that speed on the **VCUtM elevator** (taps at frames 4573-4694, about 77 s) and carries it out through the void.
- [X] [Ukikipedia, Moat Door Skip](https://ukikipedia.net/wiki/Moat_Door_Skip): only two speed sources are listed, the elevator BLJ and about 100 minutes of hyperspeed walking.
- **Not found:** any lobby or Castle Grounds method that reaches parallel universes, or a speed figure for the lobby. For H-0002 this points to VCUtM as the first known place.

## (e) Crashes when Mario or the camera is far away
| Cause | Console | Emulator | Source |
|---|---|---|---|
| Matrix entry does not fit 16.16 fixed point, for example camera 32768 or more units from what it draws | exception, crash | [S] Virtual Console clamps, no crash | [P] `math_util.c:566-591` (community comment and code) |
| Camera leaves the real map. Fix: fixed camera with R held, 6 frames to set | crash | usually fine | [P] 7161S |
| Mario touches a wall, ceiling or out of bounds while in a parallel universe. Fix: speeds of whole 4-universe steps, or let go of the stick | crash | usually fine | [P] 7161S |
| Too much speed: walking above about 12.6 million, recovery heart above about 10.7 million | crash | not stated | [X] [Ukikipedia, Crash](https://ukikipedia.net/wiki/Crash) |
| Sound: bad float read outside the volume table, mostly JP, not in mono | audio stops or game crashes | not stated | [P] write-up, [X] Ukikipedia |
| Object more than 20000 units deep is not drawn, so Mario may be far away if the camera is not | safe | safe | [P] `rendering_graph_node.c:791`, comment above it |

- [P] 7161S names the common cause: float to integer conversions outside 32 bits raise an exception on console, while emulators of that time wrapped the value. An emulator
  that skips this exception cannot prove a far-away setup.
- [P] Positions for sounds are stored before the draw check (`rendering_graph_node.c:827-829`, then `:835`), so a far, undrawn Mario still feeds the pan code.

## Ideas not found in prior art (all L0)
1. **Trigger headset overrun inside the existing 1 Key route, at the VCUtM exit.** The run already holds parallel universe speed with the camera locked in the real map, which is
   console tested, at 78 to 86 s. Camera-space x <= -79200 with |z| >= 22000 needs a distance of about 82200, so one diagonal universe (92682) or two straight ones is enough. Cost: headset menu, about 2 s.
   Distance alone does not silence every sound: volume only falls to 1 - volumeRange (`external.c:1258-1260`), but distance does lower priority (`:1033-1038`).
   *Kill test:* force Mario to such a point with the camera fixed (L2) and log every pan given to notes. If no note starts there, or no pan <= -0.1 appears, it is dead.
2. **Control the stale VCUtM model.** Reached at about 66 s, no headset, no parallel universe. The renderer walks memory that no longer holds a graph node, and several node types call a
   function pointer. *Kill test:* on the US ROM, enter VCUtM from Castle Grounds, read table entry 0x37 (table at 0x8033B4D0 in `sm64.us.map`) and dump the memory it points to on the first
   frames. If those bytes are always the same fixed data and select no function call, or nothing the player controls can move into them, it is dead.
3. **Overrun from an object that is far away while Mario stays in the map.** Avoids parallel universe speed and its crash risks. *Kill test:* list objects in Castle Grounds and VCUtM that
   play positional sounds, and read whether any can pass about 82200 units before it unloads or stops. If none, dead.

Order: 1, 2, 3. Idea 2 has the cheapest test and does not depend on H-0001. I had no fourth idea that survived a first look at the source.
Checked and dropped (L1): skipping the intro with a title demo or a leftover warp (see `baseline-1key.md`).

## Could not access
- Discord (SM64 TAS server, where the exploit was announced): cannot be searched. Open question: "Is there a clean-save version of the ACE run yet,
  and why did the first setup need the penguin race star?"
- Ukikipedia and speedrun.com refuse automated reading; only search extracts were used. Fandom and X returned an error. Twitch and YouTube gave titles only.
- The Ultimate Star Spreadsheet was not found by search. Reddit was not searched directly.
- tcrf.net served text aimed at AI agents (asking for payment and a file) instead of its bug list. It was ignored and nothing was taken from that page.
- No file was downloaded. Two public movies would help: rcombs's US 1 Key file (31.42 KB, would let us replay a full 1 Key run on our ROM and replace the E marks) and
  "Newest 1 Key 2026" (30.75 KB, JP).
