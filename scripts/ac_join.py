"""S-09 step 3: put the stored route after the landing behind a hit of the INTERPRETER build. No emulator, no RAM write: only input lists are joined.
    python scripts/ac_join.py <hit json> <poll of the landing at Castle Grounds in this setting> <route movie json> <its landing poll> <out json> [note]"""
import json, sys
import m64lib
hit, p1, src, p2, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], int(sys.argv[4]), sys.argv[5]
q, r = json.load(open(hit)), json.load(open(src))
e = m64lib.headset()[:2249] + [int(v, 16) for v in q["tail"]]
e = (e + [0x00100000] * 4000)[:p1]
f = [int(v, 16) for v in r["input"]]
e += f[p2:]
json.dump(dict(rom_sha1=r["rom_sha1"], start=r["start"], unit=r["unit"], setting="ares v148 headless vk build, CPU and RSP interpreters", polls=len(e), hit=hit, landing_poll=p1, route=src, route_landing_poll=p2,
               note=" ".join(sys.argv[6:]), ram_writes=0, input=[f"{v:08x}" for v in e]), open(out, "w"))
print(out, len(e), "last input poll", max(i for i, v in enumerate(e) if v) + 1)
