"""S-17: shared tools. Settings cm<phase> = console model of S-16, con12 / con28 = models of S-15, all with both interpreters. Own builds (scripts/cs_ares) of external/cs_src, a copy of external/cm_src.
SEARCH ONLY where states are used (L2). Never writes game memory."""
import collections, ctypes as C, hashlib, json, os, pathlib, pickle, sys, time, zlib
os.environ.setdefault("RF_HEAD", "2.6"); os.environ.setdefault("FAST_BLOCKS", "500")
import n64
import rf_lib as F
from rf_lib import L, sym
R, T = 0x00100000, sym("gGlobalTimer")
D = n64.ROOT / "runs/cs"
(D / "base").mkdir(exist_ok=True); (D / "jstates").mkdir(exist_ok=True)
def knobs(s):
    """Knob values of a setting: cm<phase in Count> = console model of S-16, cmg<phase> = with the guessed RSP words, else the older models"""
    old = dict(con12=12, con28=28, ii=0, ii8=2, con8=8, con4=4)
    if s in old: ai, ph, rx = old[s], 0, 0
    else: g = s.startswith("cmg"); ai, ph, rx = 32, int(s[3 if g else 2:] or 0), 7 if g else 5
    return [(0, 4096), (1, 0), (2, 0), (3, ai), (4, ph), (5, rx)]
LN, IX = sym("gAiBufferLengths"), sym("gCurrAiBufferIndex")


class Con:
    """One console. A second one of the same kind in a process needs its own dll copy (copy=number)."""
    def __init__(self, setting, draw=False, copy=0, extra=()):
        p = n64.ROOT / ("external/n64headless_cs_vk" if draw else "external/n64headless_cs") / (f"libn64_{copy}.dll" if copy else "libn64.dll")
        if not p.exists(): p.write_bytes(p.with_name("libn64.dll").read_bytes())
        n64.DLL = p; m = self.m = n64.N64(recompiler=False); self.draw, self.setting = draw, setting
        m.d.n64_cs_carry.restype = C.c_uint32
        self.set(setting, extra); m.frame()

    def set(self, setting, extra=()):
        self.setting = setting
        for k, v in knobs(setting) + list(extra): self.m.d.n64_rob_knob(C.c_int(k), C.c_longlong(v))

    def save(self): return self.m.save(), self.m.d.n64_cs_carry()

    def load(self, s):
        self.m.load(s[0]); self.m.d.n64_cs_set_carry(C.c_uint32(s[1]))
        if self.draw: self.m.d.n64_rob_reset()

    def base(self, head, at, setting=None):
        """State before poll at-1 of the input list head, from power-on, made once per setting"""
        f = D / "base" / f"{hashlib.md5(str(head[:at]).encode()).hexdigest()[:10]}_{at}_{setting or self.setting}.z"
        if not f.exists():                                   # in a fresh process: a second power-on in one process finds the EEPROM of the first (80 VI shorter boot, runs/cs/wrong_base)
            import subprocess
            j = f.with_suffix(f".{os.getpid()}.json"); j.write_text(json.dumps(dict(head=head[:at], at=at, set=setting or self.setting, out=str(f))))
            subprocess.run([sys.executable, __file__, str(j)], check=True, cwd=n64.ROOT); j.unlink()
        return pickle.loads(zlib.decompress(f.read_bytes()))

    def play(self, st, e, ln, cap=60, long=0, snap=None, limit=120):
        """From state st with the full list e (glitch input ends at poll ln). -> dict or None (no derail)"""
        m = self.m
        self.load(st); m.movie(e + [R] * 6000)
        m.dma_log(True)
        save, first, bad, odd, wr, fb, last, since, vi0, pre, sz, ix = m.rdram(0x207700, 0x30), None, {}, [], [], b"", None, None, 0, None, [], -1
        while True:
            if first is None and m.polls > ln - 16:
                if self.draw: fb = m.rdram(L.FB1, L.FBN)
                if snap: pre = (m.rdram(), m.rsp_mem(), m.read(m.u32(sym("gAudioTask")), 0x50))
            m.frame()
            if first is None:
                i = m.u32(IX)
                if i != ix: ix = i; sz.append(m.s16(LN + 2 * i))
            for x in m.dma_log(True):
                if x[4] == 255 and x[7] not in bad or x[4] and bad and x[7] not in bad:
                    bad[x[7]] = len(bad)
                    if first is None:
                        first, since, vi0, last, pol = (x[1] if x[2] == 0x380 and not x[0] else 0), m.vi, m.vi, m.u32(T), m.polls
                    odd.append([x[1], x[2], x[3] + 8, x[4], m.vi - vi0])
                if x[0] and x[7] in bad and (not 0x1C1000 <= x[1] < 0x201000 or x[1] + ((x[3] + 8 + x[5]) * x[4]) + x[3] >= 0x207000) and len(wr) < 40:
                    wr.append((x[1], x[3] + 8, x[4], bad[x[7]]))
            if first is None:
                if m.polls > ln + limit or m.vi > st[0][0] + 3 * limit + 900: return None
                continue
            t2 = m.u32(T)
            if t2 != last: last, since = t2, m.vi
            if m.vi - since >= max(8, long) or m.vi - vi0 >= cap + long: break
        now = m.rdram(0x207700, 0x30); fl, s = L.stars(now)
        r = dict(end=hex(first), vi=vi0, poll=pol, pic=hashlib.md5(fb[640 * 158:640 * 196]).hexdigest()[:8] if self.draw else None, wr=wr[:12], odd=odd[:6], tasks=len(bad), changed=now != save, flags=f"{fl:08x}", stars=s, alive=m.vi - since < 8, vi2=m.vi, sizes=sz[-40:])
        if snap: r["st"] = snap(pre)
        self.fb = fb
        return r


def keyer(E):
    """Function for play(snap=): name of the RSP state; the state itself is kept in runs/cs/jstates"""
    def f(pre):
        i, k = E.add(pre)
        if i < 0: return None
        g = D / "jstates" / f"{k}.z"
        if not g.exists(): g.write_bytes(E.dump(i))
        E.d.fe_drop(i)
        return k
    return f


def done(path):
    return [json.loads(l) for l in open(path) if l.endswith("\n")] if pathlib.Path(path).exists() else []

if __name__ == "__main__":                                   # make one base state from power-on, input only
    q = json.load(open(sys.argv[1])); out = pathlib.Path(q["out"])
    n64.DLL = n64.ROOT / "external/n64headless_cs/libn64.dll"; m = n64.N64(recompiler=False); m.d.n64_cs_carry.restype = C.c_uint32
    for k, v in knobs(q["set"]): m.d.n64_rob_knob(C.c_int(k), C.c_longlong(v))
    m.movie(q["head"] + [R] * 100)
    while m.polls < q["at"] - 1: m.frame()
    g = out.with_suffix(f".{os.getpid()}"); g.write_bytes(zlib.compress(pickle.dumps((m.save(), m.d.n64_cs_carry())), 1))
    os.replace(g, out); print("base", out.name, "vi", m.vi)