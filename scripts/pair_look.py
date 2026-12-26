"""N-06: what does each input change alter in the derailed task? Compares records of pair_run.py with their plan's reference.
    python scripts/pair_look.py <run dir> [sim]"""
import hashlib
import pathlib
import pickle
import struct
import sys
from pair_model import start, writes, simulate, Sim, FB1

OPS = {0: "SPNOOP", 1: "ADPCM", 2: "CLEAR", 3: "ENVMIX", 4: "LOADB", 5: "RESAMP", 6: "SAVEB", 7: "SEG", 8: "SETB", 9: "SETVOL", 10: "DMEMMOVE", 11: "LOADADPCM", 12: "MIXER",
       13: "INTERL", 14: "POLEF", 15: "SETLOOP"}


def alist(ram, lst):
    return list(struct.unpack(f">{lst[1] // 4}I", ram[lst[0]:lst[0] + lst[1]]))


if __name__ == "__main__":
    D = pathlib.Path(sys.argv[1])
    recs = {f.stem: pickle.load(open(f, "rb")) for f in sorted(D.glob("*.pkl"), key=lambda q: q.stem)}
    for pre in sorted({k.split("_")[0] for k in recs}):
        ref = recs.get(pre + "_ref") or next(r for k, r in recs.items() if k.split("_")[0] == pre)
        base = start(ref) if ref["derail"] else None
        for k, r in recs.items():
            if k.split("_")[0] != pre:
                continue
            if not r["derail"]:
                print(k, "no derail")
                continue
            ram, d, im, lst = start(r)
            a = alist(ram, lst)
            E, w = writes([x for x in r["pre"]["dma"] if x[1:3] != (0x364C20, 0xFC0)])
            row = ram[E + 0x1FD808:E + 0x1FE808] if E else b""
            pic = hashlib.md5(ram[FB1 + 640 * 158:FB1 + 640 * 196]).hexdigest()[:6]
            info = ""
            if base:
                b = alist(base[0], base[3])
                nd = sum(1 for i in range(min(len(a), len(b))) if a[i] != b[i])
                first = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), -1)
                ops = [OPS.get(x >> 24, "?") for x in a[::2]]
                opd = {}
                if len(a) == len(b):
                    for i in range(0, len(a), 2):
                        if a[i:i + 2] != b[i:i + 2]:
                            opd[OPS.get(a[i] >> 24, "?")] = opd.get(OPS.get(a[i] >> 24, "?"), 0) + 1
                heap = sum(1 for i in range(0x1C1000, 0x201000, 16) if ram[i:i + 16] != base[0][i:i + 16])
                info = f"words differ {nd} first {first} of {len(a)} {opd} heap16 {heap}"
            print(k, "vi", r["pre"]["vi"], "poll", r["pre"]["polls"], "list", hex(lst[0]), lst[1], "E", hex(E or 0), "pic", pic, "wr", [(hex(x), l, c) for x, l, c in w[:3]], info)
