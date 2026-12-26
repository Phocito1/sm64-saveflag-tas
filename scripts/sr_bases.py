"""S-19: base states (poll 2188 of the menu head, from power-on, input only) for the 12 phases of S-16 in runs/sr/base; those of the cs track are copied, not changed.   RF_HEAD=1.14 python scripts/sr_bases.py <part> <parts>"""
import os, shutil, sys
os.environ.setdefault("RF_HEAD", "1.14")
import cs_lib as S
from cs_lib import F, n64
OLD, S.D = S.D, n64.ROOT / "runs/sr"; (S.D / "base").mkdir(exist_ok=True)
PH = "cm0,cm30,cm1435,cm733,cm15,cm1450,cm366,cm1099,cm8,cm23,cm1443,cm1458".split(",")
if __name__ == "__main__":
    w = S.Con("cm0"); import hashlib
    for s in PH[int(sys.argv[1])::int(sys.argv[2])]:
        g = f"{hashlib.md5(str(F.H0[:2189]).encode()).hexdigest()[:10]}_2189_{s}.z"
        if (OLD / "base" / g).exists() and not (S.D / "base" / g).exists(): shutil.copyfile(OLD / "base" / g, S.D / "base" / g)
        st = w.base(F.H0, 2189, s); print(s, g, "vi", st[0][0], flush=True)
