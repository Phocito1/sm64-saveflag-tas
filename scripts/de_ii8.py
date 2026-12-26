"""S-13, RESEARCH ONLY (forced write, L2): the targets compared at the honest moment. ii8 setting (both interpreters, CPU caches count, sound lengths in steps of 8). Input list 1e8b4019 derails there and survives,
its own write goes elsewhere. One frame after the first derailed task starts (VI 4979) a real 32-byte block is put into RAM the way the RSP's DMA does it: RDRAM only, a dirty CPU line may still overwrite it.
    python scripts/de_ii8.py <target debug|eval|scr|none> <trials> <k> <n>     log runs/de/ii8.<target>.<k>.jsonl (resumable)
 debug: random blocks of pool.json, starts 0x32D570..0x32D588.   eval / scr: only blocks that the offline model calls good (eval.32.json, scr.32.json), so the rate here is "does a good block still work at the honest moment"."""
import ctypes
from de_lib import *
import de_sweep as D
what, N, k, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); LOG = O / f"ii8.{what}.{k}.jsonl"
n64.DLL = ROOT / "external/n64headless_xr/libn64.dll"; m = n64.N64(recompiler=False)
def reset(): m.d.n64_rob_knob(ctypes.c_int(3), ctypes.c_longlong(2)); m.d.n64_rob_reset()
reset(); e = [int(v, 16) for v in json.load(open(ROOT / "runs/ss/chk/1e8b4019.json"))["input"]] + [0x00100000] * 4000
m.movie(e)
while m.vi < 4978: m.frame()
S = m.save(); rng = random.Random(4100)
if what == "debug":
    pool = json.load(open(ROOT / "runs/bs/pool.json")); L = [(a, rng.choice(pool)) for _ in range(5000) for a in (0x32D570, 0x32D578, 0x32D580, 0x32D588)]
elif what == "none": L = [(None, None)]
else: L = json.load(open(O / f"{what}.32.json")); rng.shuffle(L)
L = L[:N][k::n]; done = len(LOG.read_text().splitlines()) if LOG.exists() else 0; out = open(LOG, "a"); tally = collections.Counter()
for a, d in L[done:]:
    m.load(S); reset(); m.movie(e); m.frame(1)
    if a is not None: force(m, a, bytes.fromhex(d))
    w = []; last, since = m.u32(T), m.vi
    while m.vi < 5260:
        m.frame(2); t = m.u32(T)
        if t != last: last, since = t, m.vi
        if m.vi > 5080:
            x = D.where(m)
            if x != "main" and (not w or w[-1] != x): w.append(x)
            if x in ("ending", "select"): break
        if m.u32(D.FAULT): w.append("crash"); break
        if m.vi - since > 40: w.append("stops"); break
    r = "-".join(w); tally[r] += 1; out.write(json.dumps(dict(a=a and hex(a), data=d, r=r, vi=m.vi)) + "\n"); out.flush()
print("RESULT", what, k, dict(tally))
