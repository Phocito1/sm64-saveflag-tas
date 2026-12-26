"""Make bases.bin for pool.cpp from captures (runs/imm_tasks/*.pkl, runs/pool/cap/*.pkl). Keeps derailed tasks after the first one of each trigger.
    python scripts/pool/export.py <out.bin> <pkl> ..."""
import pathlib, pickle, struct, sys, zlib
recs, names = [], []
for p in sys.argv[2:]:
    q = pickle.load(open(p, "rb")); alive = q.get("alive") if isinstance(q, dict) else None
    seen = 0
    for c in (q["tasks"] if isinstance(q, dict) else q):
        ram = zlib.decompress(c["ram"]); a, n = c["list"]; l = list(struct.iter_unpack(">II", ram[a:a + n]))
        big = [i for i, (w, b) in enumerate(l) if b & 0xFFFF > 0x600 and ((w >> 24 == 8 and not w >> 16 & 8) or w >> 24 in (2, 10))]
        seen += 1
        if seen == 1 or not big: continue
        nm = f"{'S' if alive else ''}{pathlib.Path(p).stem.replace('rsp_vc_','')}:{c['task'] + 1}"[:23]
        w, b = l[big[0]]
        kind = {2: "clear", 8: "setbuff", 10: "move"}[w >> 24]
        ld = next(((x, y) for x, y in l[big[0]:] if x >> 24 == 4), (0, 0))
        print(len(recs), nm, "vi", c["vi"], "cmds", len(l), "first big", big[0], kind, f"{w:08x} {b:08x}", "next load %08x" % ld[1], "nbig", len(big))
        recs.append(struct.pack("<III24s", a, len(l), big[0], nm.encode()) + ram + c["dmem"] + c["imem"])
pathlib.Path(sys.argv[1]).write_bytes(struct.pack("<I", len(recs)) + b"".join(recs))
