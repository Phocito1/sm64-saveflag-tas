"""Which sound, position and rate feeds each captured derailed task? Matches the resampled samples in DMEM (TEMP, 0x5c0) with the decoded sample banks.
    python scripts/pool/match.py <bases.txt-like list from export.py is not needed> <pkl> ..."""
import pathlib, pickle, struct, sys, zlib, numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); from check import Sim
raw = open("runs/smp/samples.bin", "rb").read(); ns = struct.unpack_from("<I", raw)[0]; S = [struct.unpack_from("<IIIf", raw, 4 + 16 * i) for i in range(ns)]; o = 4 + 16 * ns; tot = struct.unpack_from("<I", raw, o)[0]; W = np.frombuffer(raw, "<i2", tot, o + 4).astype(np.float32)
ids = np.zeros(tot, np.int32)
for i, x in enumerate(S): ids[x[0]:x[0] + x[1]] = i
s = Sim()
for p in sys.argv[1:]:
    q = pickle.load(open(p, "rb")); q = q["tasks"] if isinstance(q, dict) else q
    for idx, c in enumerate(q):
        ram = zlib.decompress(c["ram"]); a, n = c["list"]; l = list(struct.iter_unpack(">II", ram[a:a + n]))
        bigs = [i for i, (w, b) in enumerate(l) if b & 0xFFFF > 0x600 and ((w >> 24 == 8 and not w >> 16 & 8) or w >> 24 in (2, 10))]
        if not bigs: continue
        big = bigs[0]; env = max(i for i in range(big + 1) if l[i][0] >> 24 == 3); k = max(i for i in range(env) if l[i][0] >> 24 == 5); two = any(l[i][0] & 0xFFFF == 0xFF60 for i in range(max(0, k - 5), k))
        rate = (l[k][0] & 0xFFFF) / 32768 * (0xFF60 / 32768 if two else 1)
        d = bytearray(c["dmem"]); struct.pack_into(">I", d, 0xFF4, big * 8); s.load(ram, bytes(d), c["imem"]); s.run(0, 3000000)
        L = 0x80; t = np.array(struct.unpack(f">{L}h", s.dmem[0x5C0:0x5C0 + 2 * L]), np.float32); vol = [l[i][0] & 0xFFFF for i in range(env - 5, env - 1)]
        if np.abs(t).max() < 40: print(pathlib.Path(p).stem[-14:], c["task"] + 1, idx, "big %08x" % l[big][1], "rate %.4f" % rate, "quiet"); continue
        err = np.zeros(tot - 700, np.float32); I = range(0, 48, 3); m = len(err)
        for i in I:
            x = i * rate; j = int(x); f = x - j; err += np.abs(W[j:j + m] * (1 - f) + W[j + 1:j + 1 + m] * f - t[i])
        b = int(np.argmin(err)); sm = S[ids[b]]
        print(pathlib.Path(p).stem[-14:], c["task"] + 1, idx, "big %08x" % l[big][1], "rate %.4f" % rate, "sample %x tune %.3f len %d pos %d mean error %.0f of %.0f" % (sm[2], sm[3], sm[1], b - sm[0], err[b] / len(I), np.abs(t[:48]).mean()), flush=True)
