"""AFP1 (Accu64 1402): time from admission to the first and second promotion, per model, against the console (docs/qualification/ai.md).
    python scripts/cm_afp.py <model> [...]      reads runs/cm/scope_<model>_1402_0.bin"""
import pathlib, struct, sys
RUN = pathlib.Path(__file__).resolve().parents[1] / "runs/cm"
print("console      forward 766467..768180  reverse 813275..814487  first to second 797192..797283  first service reads length - 16")
for m in sys.argv[1:]:
    b = (RUN / f"scope_{m}_1402_0.bin").read_bytes()
    w = struct.unpack(f">{len(b) // 4}I", b)
    out = {0: [], 1: [], 2: []}
    svc = set()
    for visit in range(2):
        for order in range(2):
            for mode in range(2):
                t = w[43 + 203 * (4 * visit + 2 * order + mode):][:203]
                a = [t[82 + 19 * i: 82 + 19 * (i + 1)] for i in range(3)]
                if t[2] < 3:
                    continue
                f = lambda x, y: (a[x][0] - a[y][1], a[x][1] - a[y][0])
                out[order].append(f(1, 0))
                out[2].append(f(2, 1))
                svc.add(t[25 + 4] - a[0][9 + 3])  # offered length minus LEN at the first interrupt service
    s = lambda v: f"{min(x[0] for x in v)}..{max(x[1] for x in v)}" if v else "none"
    print(f"{m:12} forward {s(out[0])}  reverse {s(out[1])}  first to second {s(out[2])}  first service reads length - {sorted(svc)}  guest flags {w[3]:x}, {w[6]} of 8 arms done")
