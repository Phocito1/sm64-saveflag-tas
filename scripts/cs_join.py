"""S-17: full input list = menu head + glitch tail + stored route after the landing (same landing poll).  python scripts/cs_join.py <head 3.36> <hit file:line> <route json> <out json> [stereo]
stereo = control: the menu input that never selects headset (runs/ext route: see text), all else equal."""
import json, sys
import rf_menu
h, src, route, out = sys.argv[1:5]; g, i = src.rsplit(":", 1)
j = json.loads(open(g).readlines()[int(i)]); H = rf_menu.make(*map(int, h.split(".")))[:2243]; t = [int(v, 16) for v in j["tail"]]
r = json.load(open(route)); e = H + t + [int(v, 16) for v in r["input"]][len(H) + len(t):]
json.dump(dict(rom_sha1=r["rom_sha1"], start=r["start"], unit=r["unit"], setting="both interpreters, console sound model cm of S-16", polls=len(e), head=h, hit=src, route=route, route_landing_poll=2386, ram_writes=0, input=[f"{v:08x}" for v in e]), open(out, "w"))
print(out, len(e), "last input poll", max(k for k, v in enumerate(e) if v) + 1)