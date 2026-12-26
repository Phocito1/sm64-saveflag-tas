"""Skeptic review of S-11: recount of the track's own logs. No emulator."""
import collections, glob, json, os
R = "runs/ss/"
def rows(p):
    for g in sorted(glob.glob(R + p)):
        for l in open(g):
            if l.endswith("\n"): yield os.path.basename(g), json.loads(l)
# cache and poke trials
c = collections.Counter(); ex = None
for g, j in rows("cache.*.jsonl"): c["cache rows"] += 1; ex = ex or j
print(dict(c), "example", str(ex)[:400])
ex = None; k = 0
for g, j in rows("poke.*.jsonl"): k += 1; ex = ex or j
print("poke rows", k, str(ex)[:400])
# hits
H = collections.Counter(); byfile = collections.Counter(); sig = collections.defaultdict(set)
ex = None
for g, j in rows("hits.*.jsonl"):
    byfile[g] += 1
    H[j.get("mode"), j.get("pic"), "alive" if j.get("alive") else "dead", "select" if j.get("select") else "-"] += 1
    ex = ex or j
print("hits files", dict(byfile))
for a, b in sorted(H.items(), key=str): print("  ", a, b)
print("example", {a: str(b)[:80] for a, b in ex.items()})
S = collections.Counter(); ends = collections.defaultdict(collections.Counter); uniq = set(); alive_byte = 0; n = 0
for g, j in rows("surv.*.jsonl"):
    n += 1; s = g.split(".")[1]; b = bool(j["dbg"]) or any(int(w[0], 16) <= 0x32D58C < int(w[0], 16) + w[1] * (w[2] + 1) for w in j["writes"])
    S[s, "byte" if b else "no byte", "alive" if j["alive"] else "dead"] += 1
    if b: uniq.add((j["pic"], j["end"], str(j["odd"]), str(j["writes"])))
    if s in ("701", "702", "703") and not b: ends[j["odd"][0][1] if j["odd"] else None]["alive" if j["alive"] else "dead"] += 1
print("surv rows", n)
for a, b in sorted(S.items()): print("  ", a, b)
print("distinct (picture, ends, writes) among byte plays in surv:", len(uniq))
print("second ends 701-703", {a: dict(b) for a, b in ends.items()})
f = open(R + "log/force8.log").read().splitlines(); print("force8 lines", len(f)); print("\n".join(x[:230] for x in f))
