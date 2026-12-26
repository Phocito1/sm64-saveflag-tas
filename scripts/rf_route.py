"""S-12: join v3's route (S-02: drained moat, under 50 stars) to a hit of another setting. BUILDING ONLY (L2): the recompiler core plays v3 to its landing; there the save block of the real hit (from its power-on log) is
forced into RAM , because this core does not give the write itself; the input after the landing is joined to the hit's list at its own landing poll. The product is an input list without any RAM write; it counts only after verify/xr_play.py from power-on in the hit's own setting.
    python scripts/rf_route.py <hit list json> <power-on log json with the flags> <out json>"""
import json, pathlib, sys
import rs_lib
from rs_lib import *
import route_play as RP
n64.DLL = n64.ROOT / "external/n64headless_vk/libn64.dll"           # v3 needs real pictures
lst, log, out = sys.argv[1:4]
e = [int(v, 16) for v in json.load(open(lst))["input"]]
L = json.load(open(log)); block = bytes.fromhex(L["flags"][-1][2]); st = L["stars"]
v3 = [int(v, 16) for v in json.load(open("runs/saveflag_run_v3.json"))["input"]]


def landing(e, block=None):
    p = Play(); m = p.m; mv = e + [R << 16] * 3000; m.movie(mv); done = None
    while m.polls < 2235: m.frame()
    m.dma_log(True)
    while (p.lvl, p.area) != (16, 1) or m.polls < 2300:
        m.frame()
        if block and not done and any(d[4] for d in m.dma_log(True)): done = m.vi, m.polls
        if done and m.vi == done[0] + 40:                       # after the junk of this core's own derail
            for i in range(0, 0x38, 4): m.w32(0xA0207700 + i, int.from_bytes(block[i:i + 4], "big"))
        if m.vi > 9000: raise Dead("never landed " + p.info())
    m.dma_log(False); p.log = mv[:m.polls]
    return p, done


p, _ = landing(v3); q0 = p.m.polls; print("v3 landing", p.info(), flush=True)
for i in range(0, 0x38, 4): p.m.w32(0xA0207700 + i, int.from_bytes(block[i:i + 4], "big"))
p1 = next(x[3] for x in L["levels"] if x[0] == 16 and x[2] > L["derail"])          # landing poll of the hit in its own setting
print("hit lands at poll", p1, "block", p.m.read(0x80207700, 0x38).hex() == block.hex(), "stars", st, flush=True)
k = q0
prev = None
while p.area != 2 and k < len(v3):
    v = v3[k]; p.step(v >> 16, v >> 8 & 255, v & 255); k += 1
    if p.lvl == 6 and p.act != prev: prev = p.act; print("   ", p.info(), flush=True)
    if p.lvl == 6 and p.act == 0x132E: break                    # unlocking the key door
print("key door", p.info(), "v3 poll", k, flush=True)
for i in range(700):
    if p.area == 2: break
    p.step(A if p.act == 0x20001305 and i % 3 == 0 else 0, *(p.stick(p.aim(-950, -1300)) if p.act == WALK else (0, 0)))
print("upstairs", p.info(), "polls at the door", i, flush=True)
RP.must(p.area == 2, p, "castle upstairs")
RP.upstairs(p, st); RP.finish(p)
p.log = (e + [R << 16] * 4000)[:p1] + p.log[q0:]
json.dump(dict(rom_sha1="9bef1128717f958171a4afac3ed78ee2bb4e86ce", start="power-on, blank EEPROM, no Expansion Pak", unit="one u32 per controller poll: buttons<<16 | x<<8 | y", polls=len(p.log), hit=lst,
               note="S-12. Built with a forced save block in the recompiler core (L2, building only); this list itself needs no RAM write", ram_writes=0, input=[f"{v:08x}" for v in p.log]), open(out, "w"))
print("WROTE", out, len(p.log), p.info(), flush=True)
