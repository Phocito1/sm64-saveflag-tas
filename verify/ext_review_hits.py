"""Skeptic replay of runs/pair_hit_<n>.json from POWER-ON. Own detection: the save block in RDRAM is compared every video frame, and
every RSP DMA that writes to RDRAM over it is listed. No RAM write, no state, no hook.
    python verify/ext_review_hits.py <movie json> <headset|stereo|m64stereo|neutral> <log> [video frames after the first odd DMA]
stereo   = the 'input' list with menu polls 151..181 replaced so C-down in the options menu stops at stereo (own edit, see below)
neutral  = the same list, but the last 12 polls before the derail without buttons and stick (R kept)
The game is NOT declared dead when it stalls: it runs on for the whole time, so a very long RSP task would be seen to end."""
import json
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import rsp_vk  # noqa: E402,F401
from n64 import N64, sym  # noqa: E402

path, mode, log = sys.argv[1], sys.argv[2], open(sys.argv[3], "w")
after = int(sys.argv[4]) if len(sys.argv) > 4 else 900
e = [int(v, 16) for v in json.load(open(path))["input"]]
if mode == "stereo":                       # no presses and no stick in the sound menu window at all: the mode stays as it is at power-on
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
    from pair_verify import entries        # same edit as the author's control, checked here by reading gSoundMode
    e = entries(json.load(open(path))["tail"], "stereo12")
if mode == "neutral":
    for i in range(len(e) - 12, len(e)):
        e[i] = 0x00100000
m = N64()
m.movie(e + [0x00100000] * 6000)
T, SM = sym("gGlobalTimer"), sym("gSoundMode")
LO, HI = 0x207700, 0x207738


def say(*a):
    print(*a, file=log, flush=True)


while m.vi < 4700:
    m.frame()
say(path, mode, "polls", len(e), "sound mode (0 stereo 1 mono 3 headset)", m.u8(SM), "level", m.s16(sym("gCurrLevelNum")))
m.dma_log(True)
block, first, tasks, lastT, still, longest, end = m.rdram(LO, HI - LO), None, {}, -1, 0, 0, None
say("block at start", block.hex())
while True:
    m.frame()
    for x in m.dma_log(True):
        w, dram, sp, length, count, skip, pc, task = x
        if count:
            if task not in tasks:
                tasks[task] = len(tasks)
                say("derailed task", tasks[task], "first odd DMA vi", m.vi, "poll", m.polls, [hex(q) for q in x])
            first = first or m.vi
        if w and task in tasks:
            size = (length + 8) * (count + 1)
            if dram < HI and dram + size > LO - 0x10:
                say("DMA WRITE over the block:", hex(dram), "bytes", length + 8, "rows", count + 1, "task", tasks[task], "vi", m.vi)
    now = m.rdram(LO, HI - LO)
    if now != block:
        say("block changed vi", m.vi, now.hex(), "cpu flags", f"{m.u32(0x80207708):08x}")
        block = now
    t = m.u32(T)
    still = still + 1 if t == lastT else 0
    longest = max(longest, still)
    lastT = t
    if first and m.vi >= first + after or m.vi > 4700 + 700 + after:
        break
say("END vi", m.vi, "level", m.s16(sym("gCurrLevelNum")), "timer", m.u32(T), "still for", still, "longest", longest, "derailed tasks", len(tasks),
    "flags", f"{m.u32(0x80207708):08x}", "rsp tasks", m.rsp_tasks, "rsp pc", hex(m.rsp_reg(32)), "halted", m.rsp_reg(33))
