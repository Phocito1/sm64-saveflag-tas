"""Is the stray write address a smooth function of what the player controls? For captured derailed tasks with a real stray write, change (a) the pitch of
the note's own RESAMPLE (what the distance to Mario sets) in single steps, (b) the start position by whole samples (what an earlier or later start sets),
(c) the volume (amplitude), and follow the write addresses. Offline, RDRAM of the dump edited (research only).
    python scripts/pool/smooth.py <pkl:task> ..."""
import pathlib, pickle, struct, sys, zlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); from check import Sim
s = Sim()
def strays(ram, c, l):
    s.load(bytes(ram), c["dmem"], c["imem"]); why = s.run(0, 700000)
    normal = {b & 0xfffff8 for w, b in l if w >> 24 in (1, 3, 5, 6)}
    out = []
    for d in s.log:
        if d[0] and d[1] < 0x400000 and not (d[1] in normal) and not 0x1d7000 <= d[1] < 0x1d8e00 and (not out or out[-1] != d[1]) and len(out) < 6: out.append(d[1])
    return why, s.pc, out
for arg in sys.argv[1:]:
    p, t = arg.rsplit(":", 1); q = pickle.load(open(p, "rb")); q = q["tasks"] if isinstance(q, dict) else q
    c = next(x for x in q if x["task"] + 1 == int(t)); ram = bytearray(zlib.decompress(c["ram"])); a, n = c["list"]; l = list(struct.iter_unpack(">II", ram[a:a + n]))
    big = next(i for i, (w, b) in enumerate(l) if b & 0xFFFF > 0x600 and ((w >> 24 == 8 and not w >> 16 & 8) or w >> 24 in (2, 10)))
    k = max(i for i in range(big) if l[i][0] >> 24 == 5); w = l[k][0]; st = l[k][1]
    print("TASK", pathlib.Path(p).stem, t, "first big", big, "%08x %08x" % l[big], "note resample", k, "%08x %08x" % l[k], "base", strays(ram, c, l)[0], [hex(x) for x in strays(ram, c, l)[2]])
    for step in list(range(-12, 13)) + [-200, -100, -50, 50, 100, 200]:
        r = bytearray(ram); struct.pack_into(">I", r, a + 8 * k, (w & 0xFFFF0000) | ((w + step) & 0xFFFF)); y = strays(r, c, l); print("  pitch %+4d" % step, y[0], "%03x" % y[1], [hex(x) for x in y[2]])
    for step in range(-8, 9):    # fraction accumulator of the resampler, 1/16 sample each
        r = bytearray(ram); f = struct.unpack_from(">H", r, st + 8)[0]; struct.pack_into(">H", r, st + 8, (f + step * 0x400) & 0xFFFF); y = strays(r, c, l); print("  start %+.3f sample" % (step / 64), y[0], "%03x" % y[1], [hex(x) for x in y[2]])
