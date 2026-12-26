"""S-02: from the key door to the Grand Star, then write the full input list. Upstairs and both Bowser levels use the published movie's input (rcombs' US resync)
wherever the star count allows it (route_play.upstairs / finish).
    python scripts/rs_finish.py <state at the key door> <out movie json> <land json> [note]"""
import sys
import rs_lib
from rs_lib import *
import route_play as RP

if __name__ == "__main__":
    st, out, lj = sys.argv[1:4]
    n64.DLL = PLAIN
    p = Play().undump(st)
    L = json.loads(pathlib.Path(lj).read_text())
    res = "FINISHED"
    try:
        if p.lvl != 21:                              # under 50 stars: still at the key door, the movie's own input from here
            for i in range(400):
                if p.area == 2: break
                p.step(A if p.act == 0x20001305 and i % 3 == 0 else 0, *(p.stick(p.aim(-950, -1300)) if p.act == WALK else (0, 0)))
            RP.must(p.area == 2, p, "castle upstairs")
            RP.upstairs(p, L["stars"])
        RP.finish(p)
    except Dead as e:
        res = f"FAILED {e}"
    print("RESULT", res, p.info(), flush=True)
    forced = L.get("junk")
    d = dict(rom_sha1="9bef1128717f958171a4afac3ed78ee2bb4e86ce", start="power-on, blank EEPROM, no Expansion Pak", unit="one u32 per controller poll: buttons<<16 | x<<8 | y",
             polls=len(p.log), result=res, source=L["source"], ram_writes=1 if forced else 0, input=[f"{v:08x}" for v in p.log])
    if forced:
        d.update(level="L2: not a real run, one forced RAM write", forced_write=dict(address=L["addr"], bytes=forced, vi=L["forced"][0], poll=L["forced"][1]), source=dict(land=L["source"]))
    if res == "FINISHED": pathlib.Path(out).write_text(json.dumps(d))
