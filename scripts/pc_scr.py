"""S-20: program copies over the main level script (segment 0x15): which shifts and ends make the walk after the exit of VCUtM end in script_L2 = "The End"? Offline model de_scr.walk (S-13) on the chip program image. L1.
    python scripts/pc_scr.py   -> runs/pc/scr_good.json: [shift, end offset], then the stored copies (runs/pc/ev.*.npy) that do it"""
import pickle, sys
sys.argv = [sys.argv[0]]
from pc_lib import *
import de_scr
q = pickle.load(open(ROOT / "runs/glitch/cr3_deep.pkl", "rb")); seg, ram = q["seg"], q["ram0"]; B = seg[0x15] & 0xFFFFFF; print("segments", {hex(k): hex(v) for k, v in seg.items() if v})
rom = (ROOT / "roms/baserom.us.z64").read_bytes(); print("script in RAM at", hex(B), "same as ROM", ram[B:B + 0x900] == de_scr.S[:0x900])
im = bytearray(rom[0xE7740 - 0x80:0xE7740 - 0x80 + 0x1000]); im[0xEA0:0x1000] = ram[0x32D560:0x32D6C0]      # the boot program loads 0xF80 bytes, so the last part is live data
im = bytes(im); base = B & 0xFFF; res = collections.Counter(); good = []
for d in range(0, 0x1000, 8):                                            # image offset that lands on script offset 0
    for end in range(0x1D0, 0x258, 8):                                   # first script offset that keeps its old bytes; the copy starts before 0x1C0
        p = bytes(im[(d + a) & 0xFFF] for a in range(0x100, end)); r, z = de_scr.walk(p, 0x100); res[hex(end), r] += 1
        if r == "ending": good.append((d, end, z))
print("good (shift, end):", len(good), "shifts", len({g[0] for g in good})); print({k: v for k, v in res.items() if k[1] == "ending"}); print([(hex(a), hex(b), z) for a, b, z in good][:80])
json.dump(good, open(D / "scr_good.json", "w")); G = {(a, b) for a, b, _ in good}
for src in ("rf", "fast", "ss"):
    e = np.load(D / f"ev.{src}.npy"); T, s, L = (e[:, i].astype(np.int64) for i in (2, 3, 4)); t = (((L - 1) >> 12) + 1) * (((L - 1) & 0xFF8) + 8); w = (T < B + 0x1C8) & (T + t > B + 0x1D0) & (T + t <= B + 0x250); print(src, "copies that end in the window", int(w.sum()), "that cover the exit script", int(((T < B + 0x1E0) & (T + t > B + 0x1E0)).sum()), "of", len(e))
    k = [i for i in np.nonzero(w)[0] if s[i] >> 12 & 1 and ((int(s[i]) + B - int(T[i])) & 0xFF8, int(T[i] + t[i]) - B) in G]; print("   GOOD", len(k), [[hex(x) for x in e[i, 1:5]] for i in k[:10]])
