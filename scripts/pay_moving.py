"""RESEARCH ONLY (forced audio commands, L2). The 24-byte copy payload fired at random moments while Mario is being moved
by a random pad (fixed seed). python scripts/pay_moving.py <seed> <trials>"""
import random
import sys
from pay_lib import *
import pay_rsp

seed, trials = int(sys.argv[1]), int(sys.argv[2])
rng = random.Random(seed)
m = castle(extra=60)
s0 = m.save()
ok = 0
for i in range(trials):
    m.load(s0)
    for _ in range(rng.randint(3, 30)):
        m.pad(rng.choice([0, 0x8000, 0x2000, 0x4000, 0xA000, 0x1000]), rng.randint(-80, 80), rng.randint(-80, 80))
        m.frame(rng.randint(2, 12))
    o = obs(m)
    m.pad()
    r = pay_rsp.run(m, pay_rsp.PAYLOADS["copy132c58"], 300)
    ok += "peach" in r
    print(f"trial {i} vi {o['vi']} act {o['act']} mode {o['mode']} op {o['op']} line resident {r.get('resident')} ->",
          r.get("peach", "NO " + str(obs(m))), flush=True)
print("seed", seed, "ending reached", ok, "of", trials)
