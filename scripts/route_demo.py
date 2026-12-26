"""N-07 demo. Replays runs/route_demo.json from power-on, open loop, in a fresh process with real pictures. No save state.
The ONLY RAM write is the junk (0x20 bytes over the save flags of file A) at the video frame of the first oversized DMA: research only, L2.
    python scripts/route_demo.py <junk|none> <log> [movie.json] [shots prefix]        none = same input without the write (control)"""
import sys
from route_lib import *

mode, out = sys.argv[1], sys.argv[2]
path = sys.argv[3] if len(sys.argv) > 3 else n64.ROOT / "runs/route_demo.json"
shots = sys.argv[4] if len(sys.argv) > 4 else None
d = json.loads(pathlib.Path(path).read_text())
mv = [int(v, 16) for v in d["input"]]
j = d["forced_write"]
junk = bytes.fromhex(j["bytes"])
last = max(i for i, v in enumerate(mv) if v) + 1
p = Play(); m = p.m
m.movie(mv)
log = open(out, "w")


def say(name):
    print(f"{name:28s} {p.info()} flags {m.u32(0x80207708):08x}", file=log, flush=True)


say(f"mode {mode}, {len(mv)} polls, last input {last}")
prev = None; act0 = None; polls = 0; odd = 0; first = None; cred = False; stall = 0; done = set(); wrote = False
names = {0x1320: "door", 0x1321: "door", 0x132E: "key door unlock", 0x132F: "star door unlock", 0x1331: "star door", 0x20001305: "text box",
         0x20001306: "talk", 0x1909: "GRAND STAR cutscene", 0x390: "Bowser grabbed", 0x392: "Bowser thrown", 0x1300: "warp hole/pipe"}
CR = sym("gCurrCreditsEntry")
m.dma_log(True)
shot_at = {}
end = None
while m.vi < 20000:
    m.frame()
    n = sum(1 for x in m.dma_log(True) if x[4]) if m.polls < 2500 else 0
    odd += n
    if n and not first:
        first = m.vi, m.polls
        say("DERAIL first oversized DMA")
        ok = first == (j["vi"], j["poll"])
        say(f"  same place as recorded: {ok}")
        if mode == "junk":
            for i in range(0, 32, 4):
                m.w32(0xA0000000 + j["address"] + i, int.from_bytes(junk[i:i + 4], "big"))
            wrote = True
            say("  FORCED JUNK WRITTEN (L2)")
    if m.vi in shot_at and shots:
        p.shot(f"{shots}_{shot_at.pop(m.vi)}")
    if m.polls == polls:
        stall += 1
        if stall > 600:
            say("STALL 600 VIs without a poll"); break
        continue
    stall = 0; polls = m.polls
    k = p.lvl, p.area
    if k != prev:
        say(f"LEVEL {k[0]} area {k[1]}"); prev = k
        if shots and k == (34, 1): shot_at[m.vi + 500] = "bowser3"
    a = p.act
    if a != act0 and a in names:
        say(names[a])
        if shots and a == 0x1320 and p.lvl == 6 and p.area == 1 and p.z < 0: shot_at[m.vi + 20] = "keydoor"
        if shots and a == 0x1909: shot_at[m.vi + 60] = "grandstar"
        if shots and a == 0x392 and p.lvl == 34: shot_at[m.vi + 30] = "bowser_throw"
    act0 = a
    if polls == last: say("LAST INPUT")
    if m.u32(CR) and not cred:
        cred = True; say("CREDITS start"); end = m.vi + 1200
        if shots: shot_at[m.vi + 600] = "credits"
    if end and m.vi > end: break
    if polls > len(mv) + 1200 and not cred:
        break
say(f"END oversized DMAs {odd} wrote {wrote} credits {cred}")
