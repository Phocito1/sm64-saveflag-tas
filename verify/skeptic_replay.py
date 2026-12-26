"""Read-only skeptic replay. Own minimal binding: only init, frame, movie, polls, memory reads, DMA log, recompiler
switch and (optionally) a CPU breakpoint that reads registers. Nothing here can write memory or load a state.

    python verify/skeptic_replay.py <movie.json|orig> <cpu:rec|int> <rsp:rec|int> <hook:0|1> <log> [end_poll] [menu-edit]
cpu/rsp modes are fixed at power-on. hook=1 needs cpu int from HOOK_FROM on, and logs pan and index for every note update.
"orig" = the same menu route followed by the unchanged public movie.
menu-edit "stereo" removes the sound mode presses given in STEREO_EDIT.
"""
import ctypes as C
import hashlib
import json
import pathlib
import re
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
which, cpu, rsp, hook, logname = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4] == "1", sys.argv[5]
end_poll = int(sys.argv[6]) if len(sys.argv) > 6 else 0
edit = sys.argv[7] if len(sys.argv) > 7 else ""
HOOK_FROM = 2440
out = open(logname, "w")


def say(t):
    print(t, file=out, flush=True)


SYMS = {}
for line in (ROOT / "external/sm64/build/us/sm64.us.map").read_text().splitlines():
    g = re.match(r"\s+0x([0-9a-f]{8,16})\s+([A-Za-z_]\w*)\s*$", line)
    if g:
        SYMS.setdefault(g[2], int(g[1], 16) & 0xFFFFFFFF)

rom = ROOT / "roms/baserom.us.z64"
say("rom sha1 " + hashlib.sha1(rom.read_bytes()).hexdigest())
import os
dll = ROOT / "external" / os.environ.get("SKEPTIC_DLL", "n64headless") / "libn64.dll"
say("dll sha256 " + hashlib.sha256(dll.read_bytes()).hexdigest())

if which == "orig":
    t = [int(v, 16) for v in json.loads((ROOT / "runs/trigger_natural.json").read_text())["input"]]
    raw = (ROOT / "external/movies/us-1key-2016/userfile.bin").read_bytes()
    pub = list(struct.unpack_from(">%dI" % ((len(raw) - 0x400) // 4), raw, 0x400))
    entries = t[:220] + pub[161:]
else:
    entries = [int(v, 16) for v in json.loads(pathlib.Path(which).read_text())["input"]]
if edit:
    for part in edit.split(","):          # index:hexvalue
        i, v = part.split(":")
        entries[int(i)] = int(v, 16)
say(f"entries {len(entries)} sha256 {hashlib.sha256(struct.pack('>%dI' % len(entries), *entries)).hexdigest()}")
end_poll = end_poll or len(entries)

d = C.CDLL(str(dll))
d.n64_polls.restype = C.c_uint64
d.n64_reg.restype = C.c_uint64
for n in ("n64_r32", "n64_r16", "n64_r8", "n64_dma_count"):
    getattr(d, n).restype = C.c_uint32
rc = d.n64_init(str(rom).encode(), str(ROOT / "external/ares-src/mia/Firmware/Nintendo 64").encode(), b"", 0, 1)
assert rc == 0, rc
d.n64_recompiler(int(cpu == "rec"), int(rsp == "rec"))
d.n64_movie((C.c_uint32 * len(entries))(*entries), len(entries))
d.n64_dma_log(1)


def r32(a): return d.n64_r32(C.c_uint32(a))
def r16(a): return d.n64_r16(C.c_uint32(a))
def s16(a): return (r16(a) ^ 0x8000) - 0x8000
def flt(v): return struct.unpack(">f", struct.pack(">I", v & 0xFFFFFFFF))[0]


def dmas():
    n = d.n64_dma_count()
    b = (C.c_uint32 * (8 * max(n, 1)))()
    d.n64_dma_get(b)
    d.n64_dma_log(1)
    return [tuple(b[i * 8:i * 8 + 8]) for i in range(n)]


updates = []


def on(pc):
    updates.append((d.n64_reg(4) & 0xFFFFFFFF, flt(d.n64_reg(6))))


cb = C.CFUNCTYPE(None, C.c_uint32)(on)
hooked = False
M, L = SYMS["gMarioStates"], SYMS["gLakituState"]
total = counted = longs = big = 0
sounds, tasks, histo, wrote, bad_task, task_writes = {}, {}, {}, set(), set(), 0
vi, last_poll, state, still, timer = 0, -1, hashlib.sha256(), 0, -1
while d.n64_polls() < end_poll and still < 240:
    if hook and not hooked and d.n64_polls() >= HOOK_FROM:
        d.n64_recompiler(0, int(rsp == "rec"))
        d.n64_break(C.c_uint32(SYMS["note_set_vel_pan_reverb"]), 1)
        d.n64_on_cpu(cb)
        hooked = True
        say(f"hook on at vi {vi} poll {d.n64_polls()}")
    d.n64_frame()
    vi += 1
    p = d.n64_polls()
    t = r32(SYMS["gGlobalTimer"])
    still = still + 1 if t == timer and p > 5 else 0
    timer = t
    log = dmas()
    total += len(log)
    odd = [e for e in log if e[4]]
    counted += len(odd)
    lg = [e for e in odd if e[3] == 0xFF8 and e[4] == 255]
    longs += len(lg)
    keep = [e for e in log if e[7] >= 10105] if vi > 5300 else []
    bad_task = {e[7] for e in odd} | bad_task
    for e in keep:
        if e[7] in bad_task or e[7] - 1 in bad_task:
            if e[0] and e[1] not in wrote:
                say(f'   NEW WRITE ADDRESS dram {e[1]:06x} sp {e[2]:04x} len {e[3]:03x} count {e[4]} task {e[7]}')
            task_writes += bool(e[0])
    for e in log:
        if e[0]:
            wrote.add(e[1])
        if e[3] >= 0x800:
            big += 1
            histo[(e[0], e[3], e[4])] = histo.get((e[0], e[3], e[4]), 0) + 1
    mode = d.n64_r8(C.c_uint32(SYMS["gSoundMode"])) & 0xFF
    if mode not in sounds:
        sounds[mode] = (vi, p)
        say(f"sound mode {mode} first at vi {vi} poll {p}")
    if p != last_poll:
        state.update(struct.pack(">4I", *(r32(M + a) for a in (0x3C, 0x40, 0x44, 0x0C))))
        if p in (230, 1000, 1900, 2300, 2460, 2470, 2480, 2484):
            say(f"poll {p} vi {vi} timer {t} state {state.hexdigest()[:16]} lvl {s16(SYMS['gCurrLevelNum'])} pos "
                f"{[round(flt(r32(M + a))) for a in (0x3C, 0x40, 0x44)]}")
        last_poll = p
    notes = r32(SYMS["gNotes"])
    hp = []
    if notes >> 24 == 0x80 and vi > 400:
        for i in range(16):
            n = notes + i * 0xC0
            right, left = r16(n + 0xC), r16(n + 0xE)
            if right > 0x40 or left > 0x40:
                hp.append((i, f"en {d.n64_r8(C.c_uint32(n)) >> 7 & 1} R {right:04x} L {left:04x} pR {r16(n + 0x10):04x} pL {r16(n + 0x12):04x}"))
    if odd or hp:
        say(f"vi {vi} poll {p} timer {t} tasks {sorted({e[7] for e in log})} counted {len(odd)} long {len(lg)} notes {hp}")
        for e in odd:
            tasks[e[7]] = tasks.get(e[7], 0) + 1
            say(f"   dma {'W' if e[0] else 'R'} dram {e[1]:06x} sp {e[2]:04x} len {e[3]:03x} count {e[4]} skip {e[5]:03x} pc {e[6]:03x} task {e[7]}")
        if lg:
            k = log.index(lg[0])
            for e in log[max(0, k - 6):k]:
                say(f"   before: {'W' if e[0] else 'R'} dram {e[1]:06x} sp {e[2]:04x} len {e[3]:03x} task {e[7]}")
    low = [u for u in updates if int(u[1] * 10) < 0 or u[1] >= 12.8]
    if low:
        say(f"   hook: {[((a - notes) // 0xC0, round(v, 3), int(v * 10)) for a, v in low]}")
    updates.clear()
say(f"writes in the bad task and the next {task_writes} distinct write addresses {len(wrote)}\nSUMMARY movie {which} edit '{edit}' cpu {cpu} rsp {rsp} hook {hook}: vi {vi} poll {d.n64_polls()} still {still} dmas {total} "
    f"with count {counted} long {longs} length>=0x800 {big} {histo} tasks {tasks} sound modes {sounds} state {state.hexdigest()[:16]}")
