"""Read-only recount of the N-01 farm and focus logs: distinct outcomes, bank 0x20 writes, spread of write addresses.
    python verify/novel_recount.py"""
import collections, glob, json, math
fs = sorted(glob.glob("runs/tol/farm.10[123].jsonl"))
n = 0; outc = collections.Counter(); pics = collections.Counter(); b20 = []; per = {}
low = collections.Counter(); ctl = 0; banks = collections.Counter()
for f in fs:
    mine = set(); cur = None
    for l in open(f):
        r = json.loads(l)
        if "pic" in r: pics[r["pic"]] += 1
        for end, vi, w in r.get("real", []):
            n += 1
            k = json.dumps([end, w]); outc[k] += 1; mine.add(k)
            for a, ln, t in w:
                if 0x200000 <= a < 0x210000: b20.append((hex(a), hex(ln), t, f[-9:]))
                if a < 0x400000: banks[a >> 16] += 1
    per[f] = mine
print("real derails", n, "distinct (list end + writes) over all seeds", len(outc), "| per seed", {k[-9:]: len(v) for k, v in per.items()})
print("outcomes with no write recorded outside the audio heap", sum(c for k, c in outc.items() if json.loads(k)[1] == []))
print("pictures", sum(pics.values()), "distinct", len(pics))
print("bank 0x20 writes", b20)
u = {json.loads(k)[0] for k in outc}
print("distinct list ends", len(u), "0x1D2220 seen", 0x1D2220 in u)
# offline table: which picture/end pairs carry the 1680 writes?
first = []; src = collections.Counter()
for t in range(22):
    cur = None
    for l in open(f"runs/tol/pics_all{t}.txt"):
        q = l.split()
        if not q or q[0] not in "PQ": continue
        for w in q[4:5]:
            p = w.split(":")
            if len(p) >= 3 and p[1] == "20":
                a = int(p[0], 16)
                if 0x200000 <= a < 0x210000: first.append((a, q[1], q[2], q[3], t)); 
A = collections.Counter(a for a, *_ in first)
print("offline bank 0x20 writes", len(first), "distinct addresses", len(A), "most common", [(hex(a), c) for a, c in A.most_common(8)])
print("sample row", first[:3])
print("distinct (col1)", len({x[1] for x in first}), "distinct (col2)", len({x[2] for x in first}), "distinct col1+col2+address", len({(x[1], x[2], x[0]) for x in first}))
h = collections.Counter(a >> 12 & 15 for a in A); print("distinct addresses per 0x1000 in bank", {hex(k): h[k] for k in range(16)})
print("nearest distinct addresses to the four starts", sorted((min(abs(a - 0x2076F0), abs(a - 0x207708)), hex(a)) for a in A)[:6])
z = [json.loads(l) for f in glob.glob("runs/tol/focus.1[123].jsonl") for l in open(f)]
print("focus last lines", [str(x)[:200] for x in z])
