"""Make the inputs of scripts/smp/enum.cpp.

    python scripts/smp_export.py samples <out.bin>          every sample of the sound banks used by the sound player, decoded
    python scripts/smp_export.py bases <out.bin> <pkl>...   captured audio tasks with a pan group that is out of range
"""
import json
import pickle
import zlib
from smp_lib import *
from n64 import sym


def be(f, b, o): return struct.unpack_from(">" + f, b, o)


def samples():
    ctl = (ROOT / "external/sm64/build/us/sound/sound_data.ctl").read_bytes()
    tbl = (ROOT / "external/sm64/build/us/sound/sound_data.tbl").read_bytes()
    n = be("H", ctl, 2)[0]
    found = {}
    for b in range(n):
        co, cl = be("II", ctl, 4 + 8 * b)
        to, tl = be("II", tbl, 4 + 8 * b)
        bank = ctl[co + 16:co + cl]
        ni, nd = be("II", ctl, co)
        snd = []
        dp = be("I", bank, 0)[0]
        if nd and dp:
            for d in range(nd):
                p = be("I", bank, dp + 4 * d)[0]
                if p: snd.append(be("If", bank, p + 4))
        for i in range(ni):
            p = be("I", bank, 4 + 4 * i)[0]
            if p:
                for k in range(3):
                    snd.append(be("If", bank, p + 8 + 8 * k))
        for sp, tune in snd:
            if not sp: continue
            z, addr, loop, book, size = be("IIIII", bank, sp)
            key = to + addr
            if key in found:
                found[key][4].add(b); found[key][5].add(round(tune, 5)); continue
            st, en, cnt, _ = be("IIiI", bank, loop)
            order, npred = be("ii", bank, book)
            coef = be("%dh" % (8 * order * npred), bank, book + 8)
            found[key] = (tbl[key:key + size], (st, en, cnt), order, coef, {b}, {round(tune, 5)})
    return found


def decode(data, order, coef):
    """Same arithmetic as cmd_ADPCM of rsp/audio.s (two predictor columns, sums shifted right by 11, saturated)."""
    out, p1, p2 = [0] * 16, 0, 0
    for f in range(0, len(data) - 8, 9):
        h = data[f]
        sh, pr = h >> 4, h & 15
        c = coef[16 * pr:16 * pr + 16]
        if len(c) < 16: c = (0,) * 16
        a, b = c[:8], c[8:]
        res = []
        for x in data[f + 1:f + 9]:
            res += [((x >> 4) ^ 8) - 8, ((x & 15) ^ 8) - 8]
        res = [r << min(sh, 12) for r in res]
        for g in (0, 8):
            e = res[g:g + 8]
            o = []
            for i in range(8):
                v = a[i] * p2 + b[i] * p1 + (e[i] << 11) + sum(e[k] * b[i - 1 - k] for k in range(i))
                v >>= 11
                o.append(max(-32768, min(32767, v)))
            p2, p1 = o[6], o[7]
            out += o
    return out[16:]


if sys.argv[1] == "samples":
    f = samples()
    items, wave, info = [], [], []
    want = set(range(0, 11))           # banks of 00_sound_player (external/sm64/sound/sequences.json)
    for key, (d, loop, order, coef, banks, tunes) in sorted(f.items()):
        if not banks & want: continue
        w = decode(d, order, coef)[:loop[1]]
        if loop[2]: w = w + w[loop[0]:] * (1 + 4000 // max(1, loop[1] - loop[0]))
        w = w[:200000]
        items.append(struct.pack("<IIIf", len(wave), len(w), key, min(tunes)))
        info.append((hex(key), sorted(banks), len(w), loop, sorted(tunes), max(map(abs, w))))
        wave += w
    rom = (ROOT / "external/sm64/build/us/sm64.us.z64").read_bytes()
    q = sym("gHeadsetPanQuantization") - 0x80246000 + 0x1000
    L = [0] + [be("H", rom, q - 2 * i)[0] for i in range(1, 129)]
    R = [0] + [be("H", rom, q + 2 * (9 + i))[0] for i in range(1, 129)]
    with open(sys.argv[2], "wb") as o:
        o.write(struct.pack("<I", len(items)) + b"".join(items) + struct.pack("<I", len(wave)) + struct.pack("<%dh" % len(wave), *wave))
        o.write(struct.pack("<129H", *L) + struct.pack("<129H", *R))
    print("samples", len(items), "decoded length", len(wave), "of all unique samples", len(f))
    for x in info: print(*x)
else:
    recs, seen = [], []
    for pk in sys.argv[3:]:
        for c in pickle.loads(pathlib.Path(pk).read_bytes()):
            ram = zlib.decompress(c["ram"]); a, n = c["list"]; n //= 8
            l = [struct.unpack_from(">II", ram, a + 8 * i) for i in range(n)]
            big = [i for i, (x, y) in enumerate(l) if y & 0xFFFF > 0x600 and ((x >> 24 == 8 and not x >> 16 & 8) or x >> 24 in (2, 10))]
            i = big[0]
            env = max(k for k in range(i) if l[k][0] >> 24 == 3)
            gs = max(k for k in range(env) if l[k] == (0x02000200, 0x140))
            ge = min(k for k in range(env, n) if l[k][0] == 0x0C007FFF and l[k][1] >> 16 == 0x200)
            buf = next(l[k][1] for k in range(env, ge) if l[k][0] >> 24 in (4, 6) and l[k][1] & 0xF == 0) if False else next(l[k][1] for k in range(ge, env, -1) if l[k][0] >> 24 in (4, 6))
            if l[gs - 1][0] >> 24 != 5: print("skip, no resample before the group", pk, c["task"], "%08x" % l[gs - 1][0]); continue
            recs.append(struct.pack("<9I", a, n, gs - 1, gs, env, ge, l[ge - 1][1] & 0xFFFF, l[env][1], buf) + ram + c["dmem"] + c["imem"])
            print(len(recs) - 1, pk, "task", c["task"] + 1, "cmds", n, "group", gs, env, ge, "len", hex(l[ge - 1][1]), "panbuf", hex(buf))
    pathlib.Path(sys.argv[2]).write_bytes(struct.pack("<I", len(recs)) + b"".join(recs))
