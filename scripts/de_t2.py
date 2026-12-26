"""S-13, RESEARCH ONLY (L2): zeros over eval_script_op (level_script.c), does the exit of VCUtM lead to The End?"""
from de_lib import *
m, s, e = plain(5045)
t = time.time(); r = watch(m, 5200); print("control", r, time.time() - t, flush=True)
for a in (0x37E2A8, 0x37E2B0, 0x37E298, 0x37E2A0, 0x37E1A0, 0x37E1A8, 0x37E230):
    for n in (8, 32):
        m.load(s); m.movie(e + [0] * 3000); force(m, a, bytes(n)); t = time.time(); r = watch(m, 5260)
        print(hex(a), n, kind(r), r, round(time.time() - t, 2), flush=True)
