"""Read Accu64 AI scope packets (runs/cm/scope_*.bin) and compare LEN timing with the console numbers in Accu64's docs/qualification/ai.md.
    python scripts/cm_decode.py <model> [<model> ...]"""
import pathlib, struct, sys
RUN = pathlib.Path(__file__).resolve().parents[1] / "runs/cm"
CT = 46875000 / (2 * 48681812)  # Count per divider tick


def words(p):
    b = p.read_bytes()
    return struct.unpack(f">{len(b) // 4}I", b)


def d(a, b):
    x = (a - b) & 0xFFFFFFFF
    return x - (1 << 32) if x >> 31 else x


def arms(w, order):
    n, size = (1, 788 + 24) if order else (4, 788)
    for i in range(n):
        a = w[35 + i * size: 35 + (i + 1) * size]
        yield dict(mode=a[0], flags=a[1], dac=a[10:12], bit=a[12:14] if not order else None, seed=a[6:8], early=a[12:14], late=a[790:792] if order else None,
                   counter=a[18:23], offer=a[23:25], open_len=a[25:28], cut=[(a[31 + 9 * k:34 + 9 * k], a[34 + 9 * k:37 + 9 * k]) for k in range(2)])


def afd(w, order):
    r = []
    for a in arms(w, order):
        o = a["offer"][0]
        c = a["counter"]
        row = [f"mode {a['mode']} flags {a['flags']:x} first read {a['open_len'][1]}"]
        for old, new in a["cut"]:
            lo, hi = d(old[0], o), d(new[2], o)
            left = c[3] & 0xFFFF
            per = 1522
            p0, p1 = d(old[0], c[4]) - left * CT, d(new[2], c[2]) - left * CT
            half = per * CT
            k = int((p0 + p1) / (2 * half)) * half
            row.append(f"LEN-{128 - new[1]} at {lo}..{hi} from offer, phase {p0 - k:.0f}..{p1 - k:.0f}")
        row.append(f"offer {d(o, a['dac'][0])} after DACRATE")
        r.append("; ".join(row))
    return r


CONS = {9: "2179..2210 5105..5136", 10: "2248..2296 5191..5223", 11: "2558..2591 5486..5533", 12: "2179..2210 5105..5136", 13: "1851..1899 3811..3843", 14: "1282..1313 3227..3258"}
FLAG = {1402: "", 419: ""}


def aif1(w):
    """edges after the store, pooled like the qualification table"""
    out = {}
    bad = {}
    for i in range(23, 23 + 216 * 67, 67):
        t = w[i:i + 67]
        live = t[6:34]
        if t[1]:
            bad[t[1]] = bad.get(t[1], 0) + 1
        if t[2] == 0:
            out.setdefault((live, t[3]), None)
    return bad, w[3]


for m in sys.argv[1:]:
    print("=====", m)
    for t, ps in ((419, range(3, 15)), (1402, (0, 1, 2, 3, 5, 6))):
        for p in ps:
            f = RUN / f"scope_{m}_{t}_{p:x}.bin"
            if not f.exists():
                continue
            w = words(f)
            if t == 419:
                print(f"419/{p:x} flags {w[3]:x}" + (f"   console: LEN-24, LEN-32 at {CONS[p]}" if p in CONS else ""))
                for s in afd(w, p >= 9):
                    print("    ", s)
            else:
                print(f"1402/{p} words 0-9: " + " ".join(f"{x:x}" for x in w[:10]))
