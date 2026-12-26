"""RESEARCH ONLY (forced writes, L2). a) garbage in the exception vectors, b) the RESAMPLE state save as the writer."""
import random
from pay_lib import *
from pay_more import watch
import pay_rsp

m = castle(extra=60)
s = m.save()
rng = random.Random(5)
for a, n in ((0x0, 0x20), (0x20, 0x60), (0x80, 0x10), (0x100, 0x10), (0x180, 0x10), (0x8D0, 0x20)):
    res = []
    for i in range(4):
        m.load(s)
        m.frame(i)
        rawbytes(m, 0x80000000 + a, rng.randbytes(n))
        r = watch(m, 900)
        res.append(f"hang@{r['hang']}" if "hang" in r else "runs")
    print(f"random bytes at {a:#x}+{n:#x}, 900 VIs:", *res, flush=True)
m.load(s)
# SETBUFF in 0 out 0x200 count 0x10; LOADBUFF 0x132C50 (block 0x132C58 lands at in+8); RESAMPLE A_INIT, pitch 1.0
p = [0x08000000_02000010, 0x04000000_00132C50, 0x05018000_0033B250]
ok = 0
for i in range(24):
    m.load(s)
    m.frame(i)
    r = pay_rsp.run(m, p, 60)
    ok += "peach" in r
    if i < 2 or "peach" not in r:
        print(r)
print("RESAMPLE state save, ending reached", ok, "of 24")
