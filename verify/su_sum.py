"""Skeptic summary of runs/su_review/*.json (written by su_play.py). The end picture is compared with the "The End" picture after the real credits of run v3 (runs/yr_review/pic/v3_rr_until25_end.png, rr, from the S-11 review), lines 25 to 180."""
import glob, json, pathlib, struct, zlib
def rd(p):
    b = open(p, "rb").read(); w, h = struct.unpack(">II", b[16:24]); i = 8; d = b""
    while i < len(b):
        n = struct.unpack(">I", b[i:i + 4])[0]
        if b[i + 4:i + 8] == b"IDAT": d += b[i + 8:i + 8 + n]
        i += 12 + n
    r = zlib.decompress(d); return w, h, [r[y * (w * 3 + 1) + 1:(y + 1) * (w * 3 + 1)] for y in range(h)]
ref = rd("runs/yr_review/pic/v3_rr_until25_end.png"); tally = {}
script0 = None
for f in sorted(glob.glob("runs/su_review/r*_c*.json"), key=lambda f: (f.split("_")[1], f)):
    j = json.load(open(f)); p = pathlib.Path(f); b = rd(p.with_suffix(".png")); s = c = big = 0
    if b[:2] == ref[:2]:
        for y in range(25, 180):
            for x in range(0, 3 * b[0]):
                v = abs(b[2][y][x] - ref[2][y][x]); s += v; big += v > 24; c += 1
    pic = f"pic diff {s / c:5.2f} big {100 * big / c:4.1f}%" if c else "pic size " + str(b[:2])
    first = min(j["tasks"].values(), default=[None, None]); w0 = [w for w in j["writes"]][:1]
    print(f"{p.stem:18} {'GOOD' if j['good'] else 'no  '} derail {first} n={len(j['tasks'])} first write {w0[0][2:5] if w0 else None} dbg {j['final']['dbg']:02x} audio {j['final']['audio']} sound {j['sound_mode']} L25 {j['level25']} last {j['last_input']} end {j['end']} at {j['watched']} level {j['final']['level']} undef {j['undefined']} {pic}")
    tally.setdefault(p.stem.split("_")[0] + ("" if "_cm" in p.stem else " cv") + (" " + j["edit"] if j["edit"] else ""), []).append((p.stem.split("_")[1], j["good"]))
for k, v in tally.items():
    print(k, sum(g for _, g in v), "of", len(v), "fails", [n for n, g in v if not g])
