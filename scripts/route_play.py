"""N-07: play the route closed-loop from a state at Castle Grounds (after the forced junk) and write the input list. Building tool only; states are research (L2).
    python scripts/route_play.py <state name> <out movie.json> <junk json> [address hex, junk hex: other junk forced into the state, robustness test only]"""
import sys
from route_lib import *

STAND = (WALK, IDLE, LJ, LJ_LAND, 0x04000445, 0x04808459, 0x0400044A, 0x0C400202, 0x04000471, 0x0100088C)
MV = m64lib.headset()


def say(p, name):
    print(f"{name:22s} {p.info()}", flush=True)


def must(ok, p, name):
    say(p, name)
    if not ok:
        raise Dead(name)


def wet_moat(p):
    for x, z, n in ((-4100, -3500, 250), (-3850, -2200, 300), (-900, -1800, 300), (900, -1800, 300), (3750, -2250, 300), (3950, -3400, 200), (3900, -4900, 100)):
        must(swim(p, x, z, -161, n), p, "swim")


def dry_moat(p):
    must(swim(p, -4000, -4300, -700, 250), p, "swim")
    S = p.save()
    for z0 in range(-3700, -3300, 40):          # water jump to the moat floor, 370 above
        p.load(S)
        swim(p, -4000, -3000, -700, 60, limit=200, stop=lambda s: s.z > z0)
        p.step(0); p.step(A, 0, -80)
        for i in range(60):
            if p.y > -520 and not p.act & 0x800 or i > 5 and p.act & 0x2000:
                break
            p.step(A if p.act & 0x800 else 0, *p.stick(p.aim(-3900, -2000)))
        if p.y > -520:
            break
    must(p.y > -520, p, "on the moat floor")
    mash(p, lambda s: s.act in (WALK, IDLE), limit=40)
    for q in [(-3850, -2300), (-900, -1700), (900, -1700), (3400, -1950), (4300, -2500), (4000, -3600), (3950, -4300)]:
        must(run(p, [q], limit=200, near=150), p, "moat floor")


def grounds(p):
    if p.z > -4700:
        must(run(p, [(3950, -4700)], limit=200), p, "ramp")
    for q in [(4150, -5450), (4500, -5550), (4700, -5000), (4650, -3700), (4950, -2700), (4950, -1700), (4500, -550), (3400, -250), (2300, 100), (900, 250), (100, 150), (0, -120)]:
        must(run(p, [q], limit=200, near=200 if q == (4950, -1700) else 120, jump=q[0] > 900) and p.y > -100, p, "castle grounds")
    must(run(p, [(0, -1000)], stop=lambda s: s.act == 0x20001306, jump=False), p, "Lakitu text")
    must(mash(p, lambda s: s.act != 0x20001306, per=3), p, "Lakitu done")
    must(run(p, [(0, -1700)], limit=300) and run(p, [(-60, -2700)], jump=False) and
         run(p, [(-76, -3250)], near=10, jump=False, limit=60, stop=lambda s: s.act not in STAND), p, "front door")
    for i in range(300):
        if p.lvl == 6: break
        p.step()
    must(p.lvl == 6, p, "lobby")


def lobby(p):
    for i in range(400):
        if i > 5 and p.act in (IDLE, WALK): break
        p.step(A if p.act == 0x20001305 and i % 3 == 0 else 0)
    must(run(p, [(-1030, 700), (-1030, 100), (-1000, -600), (-950, -1300)], jump=False, limit=150, near=60, stop=lambda s: s.act not in STAND), p, "key door")
    for i in range(700):
        if p.area == 2: break
        p.step(A if p.act == 0x20001305 and i % 3 == 0 else 0, *(p.stick(p.aim(-950, -1300)) if p.act == WALK else (0, 0)))
    must(p.area == 2, p, "castle upstairs")


def upstairs(p, n):
    if n < 50:                                   # the baseline movie's own input, unchanged
        for v in MV[5401:5720]:
            p.step(v >> 16, v >> 8 & 255, v & 255)
        for i in range(60):
            if p.lvl == 21: break
            p.step()
        must(p.lvl == 21, p, "Bowser in the Sky")
        return
    for v in MV[5401:5561]:                      # its backwards long jumps, up to the 50 star door
        p.step(v >> 16, v >> 8 & 255, v & 255)
    p.step(A, *[MV[5561] >> s & 255 for s in (8, 0)]); p.step(0, *[MV[5562] >> s & 255 for s in (8, 0)])
    p.step(); p.step()
    must(p.z > 4850, p, "past 50 star door")
    for i in range(6): p.step()
    while p.act == 0x0C000231: p.step(0, *p.stick(p.aim(-1100, 5000)))
    jumps = air = 0
    for i in range(140):
        g = not p.act & 0x800; b = 0
        if g and p.y > 2300: break
        if g and p.x < -250 and jumps < 2:
            b = 0 if p.log[-1] >> 16 & A else A
            if b: jumps += 1; air = 0
        elif not g: air += 1; b = A if air < 20 else 0
        p.step(b, *p.stick(p.aim(-900, 4850)))
    must(hop(p, -850, 4550, 2970) and hop(p, -600, 4350, 3174), p, "third floor")
    must(run(p, [(-300, 4050), (-240, 3700)], near=60, jump=False, limit=120, stop=lambda s: s.act == 0x1331), p, "70 star door")
    for i in range(400):
        if p.act == IDLE: break
        p.step()
    for q in ((-204, 1500), (-204, -600), (-220, -2300)):
        must(run(p, [q], limit=200, lj_min=300), p, "stairs")
    S = p.save()
    for dly in range(0, 20):
        p.load(S); k = 0
        for i in range(90):
            if p.act == 0x1300 or p.lvl == 21: break
            g = not p.act & 0x800
            b = A if (g and k >= dly) or (not g and p.log[-1] >> 16 & A) else 0
            k += g
            p.step(b, *((0, 0) if p.dist(-230, -3352) < 60 else p.stick(p.aim(-230, -3352))))
        if p.act == 0x1300: break
    for i in range(100):
        if p.lvl == 21: break
        p.step()
    must(p.lvl == 21, p, "Bowser in the Sky")


def finish(p):
    for v in MV[5720:]:
        p.step(v >> 16, v >> 8 & 255, v & 255)
        if p.lvl not in (21, 34): raise Dead("fell out of the movie " + p.info())
    say(p, "last input")
    for i in range(30):
        if p.act == 0x1909: break
        p.step()
    must(p.act == 0x1909, p, "GRAND STAR")


if __name__ == "__main__":
    state, out, jf = sys.argv[1:4]
    p = Play().undump(state)
    j = json.loads((RUN / jf).read_text())
    addr = j["addr"] if isinstance(j.get("addr"), int) else 0x207700
    if len(sys.argv) > 4:
        addr = int(sys.argv[4], 16); b = bytes.fromhex(sys.argv[5])
        for i in range(0x207700, 0x207738, 4): p.m.w32(0xA0000000 + i, 0)
        for i in range(0, 32, 4): p.m.w32(0xA0000000 + addr + i, int.from_bytes(b[i:i + 4], "big"))
        j["junk"] = b.hex()
    flags, n = stars(bytes.fromhex(j["junk"]), addr)
    print(f"flags {flags:08x} stars {n} moat drained {bool(flags & 0x200)}")
    try:
        (dry_moat if flags & 0x200 else wet_moat)(p)
        grounds(p); lobby(p); upstairs(p, n)
        join = p.m.polls
        finish(p)
        res = "FINISHED"
    except Dead as e:
        res = f"FAILED {e}"
    print("RESULT", res, p.info(), flush=True)
    if res == "FINISHED" and out != "-":
        pathlib.Path(out).write_text(json.dumps({
            "rom_sha1": "9bef1128717f958171a4afac3ed78ee2bb4e86ce", "start": "power-on, blank EEPROM, no Expansion Pak",
            "level": "L2: not a real run. One forced RAM write (forced_write), everything else is controller input",
            "unit": "one u32 per controller poll: buttons<<16 | x<<8 | y", "polls": len(p.log),
            "forced_write": {"address": addr, "bytes": j["junk"], "vi": j["vi"], "poll": j["poll"], "how": "8 words through the uncached alias after the video frame with this number"},
            "source": {"survivor": j["k"], "case": j["case"], "junk_seed": j["seed"], "baseline_input_from_our_poll": join, "baseline_entry": 5720},
            "input": [f"{v:08x}" for v in p.log]}))
