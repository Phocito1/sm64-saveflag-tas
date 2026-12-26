"""N-06: active notes at the start of the derailed task, next to a reference run. Which part of the sound does an input change alter?
    python scripts/pair_notes.py <ref.pkl> <other.pkl> ..."""
import pickle
import struct
import sys
from pair_model import start
from n64 import sym


def notes(ram):
    u32 = lambda a: struct.unpack_from(">I", ram, a & 0xFFFFFF)[0]
    f32 = lambda a: struct.unpack_from(">f", ram, a & 0xFFFFFF)[0]
    base, out = u32(sym("gNotes")), {}
    for i in range(16):
        n = (base & 0xFFFFFF) + i * 0xC0
        if not ram[n] >> 7:
            continue
        snd = u32(n + 0x24)
        out[i] = dict(fl=ram[n], smp=hex(u32(snd + 4)) if 0x80000000 <= snd < 0x80400000 else hex(snd), pos=struct.unpack_from(">i", ram, n + 0x14)[0],
                      frac=struct.unpack_from(">H", ram, n + 0x20)[0], freq=round(f32(n + 0x38), 5), vL=struct.unpack_from(">H", ram, n + 0x3C)[0],
                      vR=struct.unpack_from(">H", ram, n + 0x3E)[0], pr=hex(struct.unpack_from(">H", ram, n + 0xC)[0]), pl=hex(struct.unpack_from(">H", ram, n + 0xE)[0]),
                      dma=ram[n + 3], nsc=ram[n + 5], adsr=struct.unpack_from(">h", ram, n + 8)[0])
    return out


if __name__ == "__main__":
    ref = notes(start(pickle.load(open(sys.argv[1], "rb")))[0])
    print("REF", sys.argv[1])
    for i, n in ref.items():
        print("  ", i, n)
    for f in sys.argv[2:]:
        r = pickle.load(open(f, "rb"))
        if not r["derail"]:
            continue
        a = notes(start(r)[0])
        print(f, "notes", len(a), "of", len(ref))
        for i in sorted(set(a) | set(ref)):
            if i not in a or i not in ref:
                print("  ", i, "only here" if i in a else "only in ref", a.get(i) or "")
            elif a[i] != ref[i]:
                print("  ", i, a[i]["smp"], {k: (ref[i][k], v) for k, v in a[i].items() if v != ref[i][k]})
