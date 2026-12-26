"""N-06: collect the distinct RSP states (registers and vectors, apart from the list end) of power-on records into runs/pair/states.json, most common first.
    python scripts/pair_states.py <keep> <run dir> ..."""
import json
import sys
import pair_lib as P
P.DLL = "external/pair/pair_eval2.dll"
from pair_price import states

if __name__ == "__main__":
    ev = P.Eval()
    S, n, own = {}, 0, {}
    path = {}
    for d in sys.argv[2:]:
        for f in (P.ROOT / "runs/pair" / d).glob("*.pkl"):
            path.setdefault(f.stem, f"runs/pair/{d}/{f.name}")
    S, n, own = states(ev, sys.argv[2:])
    v = sorted(S.values(), key=lambda r: (-len({x.end for x in r}), -len(r)))
    json.dump([dict(path=path[r[0].name], runs=len(r), ends=sorted({hex(x.end) for x in r})) for r in v[:int(sys.argv[1])]], open(P.ROOT / "runs/pair/states.json", "w"))
    print("records", n, "states", len(v), "pictures", len(own))
    print("runs per state", [len(r) for r in v][:50])
    print("list ends per state", [len({x.end for x in r}) for r in v][:50])
    print("all list ends", sorted({hex(x.end) for r in v for x in r}))
