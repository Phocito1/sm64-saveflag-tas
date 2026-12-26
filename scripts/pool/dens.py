"""Address density at the targets with a product estimate: P(slot) = P(low 16 bits near the target's) x P(bank), because the address of the usual stray write is
(low byte of one value, next 16-bit value). Weights: every task base counts the same.   python scripts/pool/dens.py <prefix> ...   (needs score.py output format)"""
import re, sys, numpy as np
DT = np.dtype([("run", "<u4"), ("base", "<u2"), ("donor", "<u2"), ("dram", "<u4"), ("sp", "<u4"), ("length", "<u2"), ("count", "<u2"), ("skip", "<u2"), ("flags", "<u2"), ("data", "u1", 24)])
rec, B, runs = [], {}, 0
import os; flt = os.environ.get("BASES", "")   # only task names that contain this text
for i, p in enumerate(sys.argv[1:]):
    r = np.fromfile(p + ".rec", DT); r["run"] += i << 26; rec.append(r)
    for l in open(p + ".txt"):
        if l.startswith("BASE"):
            q = l.split()
            if flt not in q[2]: continue
            b = B.setdefault(int(q[1]), [q[2], 0, 0, 0]); b[1] += int(q[4]); b[2] += int(q[6]); b[3] += int(q[8]); runs += int(q[4])
r = np.concatenate(rec); r = r[np.isin(r["base"], list(B))] if flt else r; d = r["dram"]; keep = (d >= 0x8000) & ~((d >= 0x1D7000) & (d < 0x1D8E00)) & (r["count"] == 1); r = r[keep]
_, u = np.unique((r["run"].astype(np.uint64) << np.uint64(22)) | r["dram"], return_index=True); r = r[u]; d = r["dram"]
print("runs", runs, "clean single writes at 0x8000 and up, note buffers left out:", len(r), "= per run %.4f" % (len(r) / runs), "distinct", len(np.unique(d)))
a, n = np.unique(d, return_counts=True); hot = a[n > max(3, 2e-5 * runs)]; cold = ~np.isin(d, hot); print("hot addresses", len(hot), "hold", int((~cold).sum()), "pairs:", [(hex(x), int(c)) for x, c in sorted(zip(a, n), key=lambda q: -q[1])[:16]])
print("other pairs", int(cold.sum()), "= per run %.5f" % (cold.sum() / runs)); c = d[cold]; nz = r["data"][cold].any(axis=1)
print("data not all zero: %.2f" % nz.mean(), "| bytes 4-7 not zero %.2f" % r["data"][cold][:, 4:8].any(axis=1).mean())
bank = np.bincount(c >> 16, minlength=64); print("per bank", " ".join(f"{i:02x}:{x}" for i, x in enumerate(bank)))
lowh = np.bincount((c & 0xFFFF) >> 11, minlength=32); print("low half per 0x800:", " ".join(f"{i * 0x800:04x}:{x}" for i, x in enumerate(lowh)))
for nm, sel in (("no list-end read before (sound only)", (r["flags"][cold] & 8) == 0), ("after a list-end read (picture)", (r["flags"][cold] & 8) > 0)): print("  ", nm, "pairs", int(sel.sum()), "per run %.5f" % (sel.sum() / runs), "odd bank share %.2f" % ((c[sel] >> 16) & 1).mean(), "in banks 20, 32:", int(np.isin(c[sel] >> 16, (0x20, 0x32)).sum()))
print("odd bank share %.2f, after a list-end read %.2f, more than 4 addresses %.2f" % (((c >> 16) & 1).mean(), ((r["flags"][cold] & 8) > 0).mean(), ((r["flags"][cold] & 16) > 0).mean()))
tot = 0
for name, lo, hi, pen in (("debug select 32D570-588", 0x32D570, 0x32D588, 3.0), ("save 2076F0-718", 0x2076F0, 0x207718, 0), ("save number 32DDD8-DF0", 0x32DDD8, 0x32DDF0, 0), ("credits 33B250 (address only)", 0x33B250, 0x33B250, 0), ("script word 0FA3B0-3C8 (address only)", 0xFA3B0, 0xFA3C8, 0)):
    s = (hi - lo) // 8 + 1; l = lo & 0xFFFF; hi16 = c & 0xFFFF; m = np.abs(hi16.astype(int) - l) < 0x800; pl = m.sum() / (0x1000 / 8) * s
    k = lo >> 16; bk = bank[max(k - 4, 1):k + 5]; pb = bk.mean() / max(1, len(c)); p = pl * pb / runs
    bits = -np.log2(p) if p > 0 else 99; direct = int(((d >= lo) & (d <= hi)).sum())
    print(f"{name}: {s} slots, direct hits {direct}, low half within 0x800: {m.sum()}, bank share {pb:.4f} -> {bits:.1f} bits per run" + (f", with cache loss {bits + pen:.1f}" if pen else ""))
    if "address only" not in name: tot += p * 2 ** -pen
print("pool of junk-tolerant targets: %.1f bits per run" % -np.log2(tot) if tot else "pool: none")
