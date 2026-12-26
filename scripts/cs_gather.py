"""S-17 step 1: collect every stored input that ever made a save-flag hit, as full lists from power-on. -> runs/cs/stored.jsonl {id, h (hash of the first 2190 polls), input}
Sources: runs/*/ **.json with an "input" list, and hit files of S-12 (head 2.6), S-09 (old head)."""
import collections, glob, hashlib, json, os, sys
os.environ["RF_HEAD"] = "2.6"
import m64lib, rf_menu
R = 0x00100000
HN = rf_menu.make(2, 6)[:2243]; HO = m64lib.headset()[:2249]
out, had, src = open("runs/cs/stored.jsonl", "w"), set(), collections.Counter()
def add(i, e, w):
    e = [int(v, 16) if isinstance(v, str) else v for v in e]
    if len(e) < 2260: return
    k = hashlib.md5(str(e[:2325]).encode()).hexdigest()
    if k in had: return
    had.add(k); src[w] += 1
    out.write(json.dumps(dict(id=i, h=hashlib.md5(str(e[:2190]).encode()).hexdigest()[:8], input=[f"{v:08x}" for v in e[:2420]])) + "\n")
for g in sorted(glob.glob("runs/rf/hits.*.jsonl")):
    for i, l in enumerate(open(g)):
        j = json.loads(l)
        if j.get("changed"): add("rf" + g[-9:-6] + f"_{i}", HN + [int(v, 16) for v in j["tail"]], "rf hits")
for g in sorted(glob.glob("runs/ac/*hits.*.jsonl")):
    for i, l in enumerate(open(g)):
        j = json.loads(l)
        if "tail" in j: add("ac" + g.split(".")[-2] + ("d" if "dhits" in g else "") + f"_{i}", HO + [int(v, 16) for v in j["tail"]], "ac hits")
for d in sys.argv[1:]:
    for g in sorted(glob.glob(d, recursive=True)):
        try: j = json.load(open(g))
        except Exception: continue
        if isinstance(j, dict) and isinstance(j.get("input"), list): add(g.replace("\\", "/").replace("runs/", "").replace(".json", ""), j["input"], g.replace("\\", "/").split("/")[1])
print(dict(src), len(had))
c = collections.Counter(json.loads(l)["h"] for l in open("runs/cs/stored.jsonl")); print(len(c), c.most_common(20))