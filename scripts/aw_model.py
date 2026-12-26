"""S-04: what does the second derailed task read? Offline (scripts/pool interpreter) from the RAM, DMEM and IMEM that aw_run.py saved at the start of each task.
    python scripts/aw_model.py runs/aw/base.pkl"""
import pickle
import random
import struct
import sys
import zlib
import pair_model
from pair_model import simulate
from check import Sim
from smp_lib import BOOT
from n64 import sym


def begin(s):
    ram = s["ram"] if len(s["ram"]) == 0x400000 else zlib.decompress(s["ram"])
    d, im = s["dmem"]
    w = list(struct.unpack(">16I", s["ost"][:64]))
    for i in (4, 6, 8, 10, 11, 12, 14):
        w[i] &= 0xFFFFFF if w[i] else 0
    return ram, d[:0xFC0] + struct.pack(">16I", *w), BOOT + im[len(BOOT):]


def odd(log):
    k = next((i for i, x in enumerate(log) if x[4]), None)
    return [] if k is None else log[k:]


def brief(sim, log):
    o = odd(log)
    w = [(hex(x[1]), x[3] + 8, x[4]) for x in o if x[0]]
    return f"stop {sim.why} instr {sim.instr} dmas {len(log)} odd {sum(1 for x in log if x[4])} reads {[tuple(hex(q) for q in x[1:6]) for x in o if not x[0]][:3]} writes {w[:3]}"


if __name__ == "__main__":
    q, sim = pickle.load(open(sys.argv[1], "rb")), Sim()
    for i, s in enumerate(q["starts"]):
        ram, d, im = begin(s)
        print("task", i + 1, "list", hex(s["lst"][0]), s["lst"][1], "end", hex(sum(s["lst"])))
        print("  real", {k: q["r"]["tasks"][i][k] for k in ("n", "r", "w")})
        log = simulate(sim, ram, d, im, 3000000)
        print("  own ", brief(sim, log))
        if i == 0:
            ram1 = ram
            continue
        rng = random.Random(1)
        noise = bytes(rng.randrange(256) for _ in range(4096))
        log = simulate(sim, ram, noise[:0xFC0] + d[0xFC0:], im, 3000000)
        print("  DMEM below 0xfc0 replaced by noise:", brief(sim, log))
        log = simulate(sim, ram, d, BOOT + bytes(len(im) - len(BOOT)), 3000000)
        print("  IMEM behind the boot code cleared:  ", brief(sim, log))
        fb = bytearray(ram)
        fb[0x38F800:0x400000] = bytes(0x400000 - 0x38F800)
        log = simulate(sim, bytes(fb), d, im, 3000000)
        print("  all pictures black:                 ", brief(sim, log))
        for name, a in (("gAiBuffers", sym("gAiBuffers")),):
            p = [struct.unpack(">I", ram[(a & 0xFFFFFF) + 4 * k:(a & 0xFFFFFF) + 4 * k + 4])[0] & 0xFFFFFF for k in range(3)]
            ln = [struct.unpack(">h", ram[(sym("gAiBufferLengths") & 0xFFFFFF) + 2 * k:(sym("gAiBufferLengths") & 0xFFFFFF) + 2 * k + 2])[0] for k in range(3)]
            print("  sound output buffers", [hex(x) for x in p], "samples", ln, "current", struct.unpack(">I", ram[(sym("gCurrAiBufferIndex") & 0xFFFFFF):(sym("gCurrAiBufferIndex") & 0xFFFFFF) + 4]))
            for k in range(3):
                r2 = bytearray(ram)
                for z in range(p[k], p[k] + 0xA00):
                    r2[z] = r2[z] ^ (z * 7 + 3 & 0xFF)
                log = simulate(sim, bytes(r2), d, im, 3000000)
                print("  sound output buffer", k, "changed:    ", brief(sim, log))
        # which bytes matter: flip 256-byte blocks of the audio heap, compare the first odd read after the first one
        r0 = simulate(sim, ram, d, im, 200000)
        ref = [tuple(x[:6]) for x in odd(r0)][:4]
        hot = []
        for z in range(0x1C0000, 0x207000, 0x100):
            r2 = bytearray(ram)
            for y in range(z, z + 0x100):
                r2[y] ^= 0x55
            l2 = [tuple(x[:6]) for x in odd(simulate(sim, bytes(r2), d, im, 200000))][:4]
            if l2 != ref:
                hot.append((hex(z), [tuple(hex(v) for v in x[1:5]) for x in l2[:2]]))
        print("  heap blocks that change the first four odd DMAs:", len(hot))
        for h in hot:
            print("    ", h)
