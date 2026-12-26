"""Console sound model cm of S-16 (made from glitch_trace.py by runs/tmp/mk_cm_trace.py).
Trace the save-flag glitch of a finished run from power-on. Reads memory, never writes it. Input only.

    python scripts/glitch_trace.py plain <movie.json> <out.json>     recompilers, no hook = exactly the setting of the run
    python scripts/glitch_trace.py steps <movie.json> <out.json>     the RSP runs in the interpreter with a read-only hook from two polls before the write.
                                                                     Research view of the same tasks; <out.json> says whether the DMAs and the flags stay the same
"""
import collections
import json
import pathlib
import struct
import sys

import n64

ROOT = pathlib.Path(__file__).resolve().parents[1]
n64.DLL = ROOT / "external/n64headless_cm/libn64.dll"
S = n64.sym
mode, src, out = sys.argv[1:4]
e = [int(v, 16) for v in json.load(open(src))["input"]]
m = n64.N64(recompiler=False)
import ctypes as _C
for _k, _v in ((3, 32), (4, 0), (5, 5)):
    m.d.n64_rob_knob(_C.c_int(_k), _C.c_longlong(_v))


def blocked(*a, **k):
    raise RuntimeError("blocked")


for name in ("w32", "w16", "w8", "wf32", "set_reg", "set_freg", "load", "save", "on_cpu"):
    setattr(m, name, blocked)
m.movie(e)
G, T, LV, AT, SM = S("gMarioStates"), S("gGlobalTimer"), S("gCurrLevelNum"), S("gAudioTask"), S("gSoundMode")
LAK, NOTES, QUANT = S("gLakituState"), S("gNotes"), S("gHeadsetPanQuantization")
FL = 0x80207708
r = dict(movie=src, mode=mode)


def quant():
    """What the code reads for every pan index: (left value, right value)."""
    return {i: (m.u16(QUANT + 2 * i), m.u16(QUANT + 2 * (9 - i))) for i in range(-128, 10)}


def mario():
    o = m.u32(G + 0x88)
    cam = [round(m.f32(o + 0x54 + 4 * i), 1) for i in range(3)] if o >> 24 == 0x80 else None
    return dict(vi=m.vi, poll=m.polls, act=f"{m.u32(G + 12):08x}", pos=[round(m.f32(G + 0x3C + 4 * i), 1) for i in range(3)], vel=round(m.f32(G + 0x54), 1),
                cam_space=cam, input=f"{e[m.polls - 1]:08x}" if 0 < m.polls <= len(e) else "")


def notes():
    n = m.u32(NOTES)
    res = []
    for i in range(16):
        a = n + 0xC0 * i
        b0 = m.u8(a)
        pr, pl, qr, ql = (m.u16(a + k) for k in (0xC, 0xE, 0x10, 0x12))
        if max(pr, pl, qr, ql) > 0x40:
            sb = m.u32(a + 0x34)
            res.append(dict(note=i, addr=hex(a), byte0=f"{b0:02x}", pan_right=hex(pr), pan_left=hex(pl), prev_right=hex(qr), prev_left=hex(ql), buffers=hex(sb),
                            index=[k for k, v in quant().items() if v == (pl, pr)][:4]))
    return res


def ost():
    a = m.u32(AT)
    b = m.read(a, 0x50)
    return struct.unpack(">I", b[48:52])[0] & 0xFFFFFF, struct.unpack(">I", b[52:56])[0]


def cmds(ram, a, n):
    return [f"{a + 8 * i:06x} {ram[a + 8 * i:a + 8 * i + 4].hex()} {ram[a + 8 * i + 4:a + 8 * i + 8].hex()}" for i in range(n)]


# find the write first: play up to a few polls before it, watching the flags every video frame
track = []
while m.polls < 2290 and m.vi < 9000:
    m.frame()
    if m.s16(LV) == 18 and m.polls >= 1918 and (not track or track[-1]["poll"] != m.polls):
        track.append(mario())
r["track"] = track
r["sound_mode"] = m.u8(SM)
r["quant"] = {k: [hex(x) for x in v] for k, v in quant().items() if k in (-1, -2, -3, -4, -5, -6, -7, -8, 0, 4, 9)}
r["quant_raw"] = {hex(QUANT + d): f"{m.u16(QUANT + d):04x}" for d in range(-32, 52, 2)}

if mode == "plain":
    m.dma_log(True)
    frames, bad, end = [], collections.OrderedDict(), None
    r["fb_origin"] = []
    while end is None or m.vi < end:
        pre, lst, before = m.rdram(), ost(), notes()
        polls = m.polls
        m.frame()
        log = m.dma_log(True)
        tasks = collections.OrderedDict()
        for x in log:
            tasks.setdefault(x[7], []).append(x)
        post = m.rdram()
        f = mario()
        f.update(notes=notes(), list=[hex(lst[0]), lst[1]], tasks=[])
        for k, xs in tasks.items():
            odd = [x for x in xs if x[4]]
            if not odd and k not in bad:
                continue
            bad[k] = 1
            i = next((i for i, x in enumerate(xs) if x[4]), 0)
            row = dict(task=k, dmas=len(xs), odd=len(odd), odd_first=[[hex(v) for v in x[:6]] + [hex(x[6])] for x in odd[:6]],
                       around=[[hex(v) for v in x[:7]] for x in xs[max(0, i - 6):i + 14]],
                       writes_after=[[hex(x[1]), x[3] + 8, hex(x[2])] for x in xs[i:] if x[0]][:40], reads_beyond_4mb=sum(1 for x in xs if not x[0] and x[1] >= 0x400000))
            f["tasks"].append(row)
            if odd and end is None:
                end = m.vi + 40
                r["first_vi"], r["first_poll"] = m.vi, m.polls
                E = odd[0][1]
                R = E + 0x1FD808
                r["list"] = dict(start=hex(lst[0]), size=lst[1], end=hex(lst[0] + lst[1]), odd_read=hex(E), row=hex(R))
                fb = (R - 0x3B5000)
                r["pixel"] = dict(line=fb // 640, x=fb % 640 // 2, words=pre[R:R + 16].hex(), post=post[R:R + 16].hex(),
                                  dmem_use={hex(a): pre[R + ((a - 0x380) & 0xFFF):][:16].hex() for a in (0x380, 0x10, 0x320, 0x360, 0x5C0, 0xF90, 0xFC0)})
                r["last_commands"] = cmds(pre, E - 8 * 90, 92)
                r["notes_before"] = before
                pathlib.Path(out + ".pre.bin").write_bytes(pre)
        ch = [a for a in range(0x2076C0, 0x207740, 4) if pre[a:a + 4] != post[a:a + 4]]
        if ch:
            f["save_change"] = {hex(a): [pre[a:a + 4].hex(), post[a:a + 4].hex()] for a in range(0x2076E0, 0x207718, 4)}
        for a, n in ((0x0D5248, 32), (0x072100, 32), (0x0008D0, 32)):
            if pre[a:a + n] != post[a:a + n]:
                f.setdefault("other_change", {})[hex(a)] = [pre[a:a + n].hex(), post[a:a + n].hex()]
        frames.append(f)
        if m.vi > 5200 and end is None:
            break
    r["frames"] = [f for f in frames if end and f["vi"] > r["first_vi"] - 12]
    r["flags"], r["timer"] = f"{m.u32(FL):08x}", m.u32(T)
    # the game checks this block again only when it saves; what the CPU sees
    r["cpu_view"] = m.read(0x802076F0, 0x48).hex()
else:
    while m.polls < 2312:
        m.frame()
    m.dma_log(True)
    steps, n = collections.OrderedDict(), collections.Counter()
    DEC = {0x10: "cop0"}

    def hook(pc, op):
        t = m.d.n64_rsp_tasks()
        n[t] += 1
        if op >> 26 == 0x10 and op >> 21 & 31 == 4:                         # mtc0
            rt, rd = op >> 16 & 31, op >> 11 & 31
            if rd in (0, 1, 2, 3, 4):
                steps.setdefault(t, []).append(("mtc0", n[t], pc, rd, m.rsp_reg(rt)))
        elif pc == 0x10C:                                                    # jr $2 of the command dispatch
            steps.setdefault(t, []).append(("cmd", n[t], pc, *(m.rsp_reg(i) for i in (26, 25, 2, 28, 27, 30, 29))))
        elif pc & 3 or pc < 0x80 or op & 0xFC00003F == 0xD:                  # odd places: misaligned, boot code, break
            steps.setdefault(t, []).append(("pc", n[t], pc, op))

    m.on_rsp(hook)
    log, base = [], m.vi
    for _ in range(16):
        m.frame()
        log += [(m.vi, *x) for x in m.dma_log(True)]
    odd = collections.OrderedDict()
    for x in log:
        if x[5]:
            odd.setdefault(x[8], x[0])
    r["odd_tasks"] = {k: v for k, v in odd.items()}
    r["dma"] = {k: [[x[0]] + [hex(v) for v in x[1:8]] for x in log if x[8] == k] for k in odd}
    for k in r["dma"]:
        i = next(i for i, x in enumerate(r["dma"][k]) if x[5] != "0x0")
        r["dma"][k] = r["dma"][k][max(0, i - 4):i + 60]
    r["steps"] = {}
    for k in odd:
        s = steps.get(k, [])
        i = next((i for i, x in enumerate(s) if x[0] == "mtc0" and x[3] == 2 and x[4] >> 12 & 0xFF), len(s) - 1)
        r["steps"][k] = dict(instructions=n[k], events=[[x[0], x[1]] + [hex(v & 0xFFFFFFFF) for v in x[2:]] for x in s[max(0, i - 400):i + 400]])
    r["flags"], r["vi"] = f"{m.u32(FL):08x}", m.vi
json.dump(r, open(out, "w"), indent=1)
print("done", mode, "vi", m.vi, "flags", r["flags"])
