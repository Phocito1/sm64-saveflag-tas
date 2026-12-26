"""S-17: play tails with real pictures from the base states of many settings (L2, input only).  RF_HEAD=3.36 python scripts/cs_try.py <rf ids, comma separated> <settings> [long]  -> runs/cs/try.jsonl"""
import json, sys
import cs_lib as S
from cs_lib import D, F
c = S.Con("cm0", True); o = open(D / "try.jsonl", "a"); lg = int(sys.argv[3]) if len(sys.argv) > 3 else 60
for i in sys.argv[1].split(","):
    a, b = i.split("_")
    g = (D / f"hits.{a[2:]}.jsonl") if a.startswith("cs") else n if (n := S.n64.ROOT / f"runs/rf/hits.{a}.jsonl") else 0
    t = json.loads(open(g).readlines()[int(b)])["tail"]
    for s in sys.argv[2].split(","):
        st = c.base(F.H0, F.HEAD, s); c.set(s); r = c.play(st, F.H0 + [int(v, 16) for v in t], F.HEAD + len(t) - 2, cap=lg, long=40)
        o.write(json.dumps(dict(id=i, head=F.HTAG, set=s, **(r or {}))) + "\n"); o.flush()
        print(i, F.HTAG, s, r and (r["end"][-4:], r["pic"], r["changed"], r["flags"], r["stars"], r["alive"], r["vi"], r["vi2"], r["tasks"], r["wr"][:5]), flush=True)