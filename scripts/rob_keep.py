"""S-03 step 3: how many inputs keep their first derailed write and list end between setups.   python scripts/rob_keep.py <reference batch.jsonl> <other.jsonl> .."""
import json
import sys
load = lambda f: {json.loads(l)["name"]: json.loads(l) for l in open(f)}
W = lambda r: (tuple(map(tuple, r["first"][:1])))
ref = load(sys.argv[1])
print("reference", sys.argv[1], "inputs", len(ref), "derails", sum(r["derail"] is not None for r in ref.values()), "with a first write", sum(bool(r["first"]) for r in ref.values()),
      "hits on the save block", sum(r["changed"] for r in ref.values()))
for f in sys.argv[2:]:
    o = load(f)
    for tag in ("", "rand_", "known"):
        k = [n for n in ref if n in o and (n.startswith("rand_") if tag == "rand_" else not n.startswith("rand_") if tag == "known" else True) and ref[n]["derail"]]
        if not k:
            continue
        der = sum(o[n]["derail"] is not None for n in k)
        wr = [n for n in k if ref[n]["first"]]
        hit = [n for n in k if ref[n]["changed"]]
        print(f"{f.split('batch_')[-1][:-6]:10} {tag or 'all':6} n {len(k):3} derail {der:3} same picture {sum(o[n]['pic'] == ref[n]['pic'] for n in k):3} same list end {sum(o[n]['end'] == ref[n]['end'] for n in k):3} same first write (or none in both) {sum(W(o[n]) == W(ref[n]) for n in k):3}",
              f"| of {len(wr)} with a write: same {sum(W(o[n]) == W(ref[n]) for n in wr)} | save block hits {len(hit)}: still changed {sum(o[n]['changed'] for n in hit)}, same bytes {sum(o[n]['block'] == ref[n]['block'] for n in hit)} | new hits {[n for n in k if o[n]['changed'] and not ref[n]['changed']]}")
