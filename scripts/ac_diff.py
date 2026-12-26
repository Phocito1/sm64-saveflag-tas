"""S-09 step 1: compare the first derailed audio task of the captures runs/ac/cap_<x>_<setup>.pkl: registers at the wipe read, command list, buffer sizes.  python scripts/ac_diff.py <x>"""
import ctypes as C, hashlib, pickle, struct, sys, collections
import fast_lib as L
E = L.Eval()
X = sys.argv[1]
R = {}
for s in ("rr", "ri", "ir", "ii"):
    q = pickle.load(open(f"runs/ac/cap_{X}_{s}.pkl", "rb"))
    i, k = E.add(q["first"]["snap"])
    a, v, acc = (C.c_uint32 * 32)(), (C.c_int16 * 256)(), (C.c_int64 * 8)()
    if i >= 0:
        E.d.pe_regs(i, a, v); E.d.pe_acc(i, acc)
    ost = struct.unpack(">16I", q["first"]["snap"][2][:64])
    la, ls = ost[12], ost[13]
    R[s] = dict(q=q, i=i, k=k, a=list(a), v=[tuple(v[8 * j:8 * j + 8]) for j in range(32)], acc=list(acc), end=E.ev.info(i)[0] if i >= 0 else 0, list=q["first"]["snap"][0][la & 0xFFFFFF:(la & 0xFFFFFF) + ls], la=la, ls=ls)
    f = q["first"]
    fb = f["snap"][0][0x3B5000:0x3B5000 + 0x25800]
    print(s, "derail vi", f["vi"], "timer", f["timer"], "state", k, "end", hex(R[s]["end"]), "list", hex(la), hex(ls), "end of list", hex(la + ls), "pic", hashlib.md5(fb[640 * 158:640 * 196]).hexdigest()[:8], "md5 list", hashlib.md5(R[s]["list"]).hexdigest()[:8],
          "afc", q["lists"][-1][6] if q["lists"] else None)
    if i >= 0:
        w, st, vb = E.ev.eval(i, fb)
        print("   offline writes", [(hex(x[0]), x[1], x[2]) for x in w[:4]], "real", [(hex(x[1]), x[3] + 8, x[4]) for x in f["dma"] if x[0] and f["dma"].index(x) > next(n for n, y in enumerate(f["dma"]) if y[4])][:4])
b = R["rr"]
for s in ("ri", "ir", "ii"):
    r = R[s]
    print("==", s, "against rr")
    print(" scalar regs that differ", {j: (hex(b["a"][j]), hex(r["a"][j])) for j in range(32) if b["a"][j] != r["a"][j]})
    print(" vector regs that differ", [j for j in range(32) if b["v"][j] != r["v"][j]])
    for j in range(32):
        if b["v"][j] != r["v"][j]:
            print("   v%d" % j, [f"{x & 0xffff:04x}" for x in b["v"][j]], [f"{x & 0xffff:04x}" for x in r["v"][j]])
    print(" acc differ", [f"{x & 0xffffffffffff:012x}" for x in b["acc"]], [f"{x & 0xffffffffffff:012x}" for x in r["acc"]])
    A = [b["list"][8 * n:8 * n + 8].hex() for n in range(b["ls"] // 8)]
    D = [r["list"][8 * n:8 * n + 8].hex() for n in range(r["ls"] // 8)]
    import difflib
    ops = [o for o in difflib.SequenceMatcher(None, A, D, autojunk=False).get_opcodes() if o[0] != "equal"]
    print(" list commands", len(A), len(D), "changed blocks", len(ops), "first", [(o, A[o[1]:o[2]][:3], D[o[3]:o[4]][:3]) for o in ops[:6]])
