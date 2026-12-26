"""S-12: list end and RSP state of the fast hits in another setting, and whether that state can hit this picture at all.  python scripts/rf_states.py <setting>"""
import collections, glob, json, os, sys, zlib
os.environ["FAST_BLOCKS"] = "500"
import rf_lib as F
from rf_lib import L, D
w = F.World(sys.argv[1]); E = L.Eval(); E.ev.add(*L.P_first())
FB = {}
for g in glob.glob(str(D / "cams.*.jsonl")):
    for l in open(g):
        if l[9:17] not in FB and l.endswith("\n"): FB[l[9:17]] = zlib.decompress(bytes.fromhex(json.loads(l)["fb"]))
for g in sorted(glob.glob(str(D / "hits.4*.jsonl"))):
    for i, l in enumerate(open(g)):
        j = json.loads(l); a = w.sound(w.base, j["tail"])
        if not a or not a[0]: print(g[-9:-6], i, "no derail"); continue
        k, s = E.add(a[1]); (D / "jstates" / f"{s}.z").write_bytes(E.dump(k))
        hs = [(hex(h[2])[-4:], f"{h[7]:08x}", L.stars(h[5:])[1], h[4]) for h in L.cells(E, [k], [FB[j["pic"]]], list(range(0x1D1C00, 0x1D20E0, 8)), 4)]
        print(g[-9:-6], i, "ii8:", j["end"][-4:], j["st"][:4], j["flags"], "|", sys.argv[1] + ":", hex(a[0])[-4:], s[:6], "can hit at", hs, flush=True)
