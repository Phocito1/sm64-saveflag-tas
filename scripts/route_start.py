"""Stage 0: power-on, headset menu, VCUtM, real survived derail (survivor k), forced junk, warp floor, Castle Grounds. Writes a state per case.
    python scripts/route_start.py <k> <case: wet|dry|none> [name, address hex, junk hex]"""
import sys
from route_lib import *

k, case = int(sys.argv[1]), sys.argv[2]
e = survivor(k)
name, addr = case, 0x207700
p = Play()
m = p.m
seed, junk = find_junk(case == "dry") if case != "none" else (None, None)
if len(sys.argv) > 3:
    name, addr, junk, seed = sys.argv[3], int(sys.argv[4], 16), bytes.fromhex(sys.argv[5]), None
movie = e + [R << 16] * 900
m.movie(movie)
while m.polls < 2240:
    m.frame()
m.dma_log(True)
wrote = None
odd = 0
t0 = m.vi
while (p.lvl, p.area) != (16, 1) or m.polls < 2300:
    m.frame()
    n = sum(1 for d in m.dma_log(True) if d[4])
    odd += n
    if n and not wrote:
        wrote = m.vi, m.polls
        if junk:
            for i in range(0, 32, 4):
                m.w32(0xA0000000 + addr + i, int.from_bytes(junk[i:i + 4], "big"))
    if m.vi - t0 > 3000:
        print("stuck", p.info())
        sys.exit(1)
m.dma_log(False)
p.log = movie[:m.polls]
print(f"k {k} {case} seed {seed} junk {junk.hex() if junk else None} flags/stars {stars(junk, addr) if junk else None} "
      f"derail DMA first seen vi/poll {wrote}, oversized DMAs {odd}", flush=True)
print(p.info())
for _ in range(8):
    p.step(0)
print(p.info(), "save flags", hex(m.u32(0x80207708)), "hud stars", m.s16(M + 0xAA))
p.dump(f"grounds_{name}")
json.dump({"k": k, "case": case, "seed": seed, "junk": junk.hex() if junk else None, "addr": addr,
           "vi": wrote[0], "poll": wrote[1]}, open(RUN / f"junk_{name}.json", "w"))
p.shot(f"grounds_{name}")
