"""CPU corruption hunt: Python side of the store/load/call watch (own build, external/n64headless_cor).

    from cor_lib import Cor
    c = Cor(); c.on(flag=False) ... c.events()
Regions: one id per symbol (statics included), per field of an object slot, per field of gMarioStates, per main_pool_alloc call site.
Reading only. Anything a caller writes to memory is research only and must be labelled.
"""
import collections
import ctypes as C
import pickle
import zlib

import numpy as np

import n64

n64.DLL = n64.ROOT / "external/n64headless_cor/build2/libn64.dll"   # build2 adds stale pointer tags (event P)
import cor_syms  # noqa: E402
from n64 import N64  # noqa: E402

RUNS = n64.ROOT / "runs/cor"
OBJ, OBJ_SIZE = cor_syms.addr("gObjectPool"), 0x260
MARIO = cor_syms.addr("gMarioStates")
GFX = cor_syms.addr("gGfxPools")
KIND = {ord(k): v for k, v in dict(N="new region", C="new code", W="wild store", T="text store", S="store to freed object",
                                   R="wild load", J="odd call", L="load from freed object", X="exception", P="stale object pointer").items()}
WATCH = [("gSurfacesAllocated", 4), ("gSurfaceNodesAllocated", 4), ("gMatStackIndex", 2), ("gObjectCounter", 4),
         ("sTextLabelsCount", 2), ("gNumStaticSurfaces", 4), ("gDisplayListHead", 4), ("gGfxPoolEnd", 4), ("gfx bytes free", 4),
         ("gCurrAudioFrameDmaCount", 4), ("sSoundRequestCount", 1)]


class Cor(N64):
    def __init__(self, **kw):
        super().__init__(recompiler=False, **kw)
        self.recompiler(cpu=False, rsp=True)
        t, _ = cor_syms.table()
        reg = np.zeros(0x100000, np.uint16)
        kind = np.zeros(65536, np.uint8)
        func = np.zeros(0x20000, np.uint8)
        self.names = {0: "nowhere", 39998: "heap block header", 39999: "heap free"}
        for i, (a, b, nm, k) in enumerate(t):
            lo, hi = (a & 0x3FFFFF) >> 2, ((b & 0x3FFFFF or 0x400000) + 3) >> 2
            reg[lo:hi] = i + 1
            self.names[i + 1] = nm
            if k == "t":
                kind[i + 1] = 1
                func[lo >> 3] |= 1 << (lo & 7)
        for s in range(240):
            a = ((OBJ + s * OBJ_SIZE) & 0x3FFFFF) >> 2
            reg[a:a + 152] = np.arange(10000, 10152)
        kind[10000:10152] = 2
        for f in range(152):
            self.names[10000 + f] = f"object+{f * 4:x}"
        a = (MARIO & 0x3FFFFF) >> 2
        reg[a:a + 50] = np.arange(10200, 10250)
        for f in range(50):
            self.names[10200 + f] = f"mario+{f * 4:x}"
        for p in range(2):      # struct GfxPool: 6400 commands then the task header
            a = ((GFX + p * 0xC850) & 0x3FFFFF) >> 2
            reg[a:a + 0x3200], reg[a + 0x3200:a + 0x3214] = 10300 + 2 * p, 10301 + 2 * p
            self.names[10300 + 2 * p], self.names[10301 + 2 * p] = f"gfx pool {p}", f"gfx pool {p} task"
        pool = (C.c_uint32 * 6)(*(cor_syms.addr(x) for x in ("main_pool_alloc", "main_pool_free", "main_pool_pop_state",
                                                            "sPoolListHeadL", "sPoolListHeadR", "unload_object")))
        d = self.d
        d.cor_add.argtypes = d.cor_reset.argtypes = [C.c_void_p, C.c_uint32]
        for f in ("cor_keys", "cor_regions", "cor_set_regions", "cor_get", "cor_sites", "cor_watch_get"):
            getattr(d, f).argtypes = [C.c_void_p] + ([C.c_int] if f == "cor_watch_get" else [])
        d.cor_set_sites.argtypes = [C.c_void_p, C.c_uint32]
        d.cor_setup(reg.ctypes.data_as(C.c_void_p), kind.ctypes.data_as(C.c_void_p), func.ctypes.data_as(C.c_void_p),
                    C.c_uint32(OBJ), pool)
        for nm, size in WATCH[:8]:
            d.cor_watch(C.c_uint32(cor_syms.addr(nm)), size)
        d.cor_watch(C.c_uint32(4), 4)      # computed: gfx bytes free
        for nm, size in WATCH[9:]:
            d.cor_watch(C.c_uint32(cor_syms.addr(nm)), size)

    def on(self, flag=False): self.d.cor_on(1, int(flag))
    def off(self): self.d.cor_on(0, 0)

    def keys(self):
        n = self.d.cor_keys(None)
        a = np.zeros(n, np.uint64)
        self.d.cor_keys(a.ctypes.data)
        return a

    def reset_keys(self, a): self.d.cor_reset(a.ctypes.data, len(a))
    def add_keys(self, a): self.d.cor_add(a.ctypes.data, len(a))

    def sites(self):
        a = np.zeros(max(self.d.cor_sites(None), 1), np.uint32)
        self.d.cor_sites(a.ctypes.data)
        return a

    def region(self, i):
        if i >= 40000:
            s = self.sites()
            return "heap from " + cor_syms.name(int(s[i - 40000])) if i - 40000 < len(s) else f"heap site {i - 40000}"
        return self.names.get(i, str(i))

    def events(self):
        n = self.d.cor_count()
        a = np.zeros((max(n, 1), 8), np.uint32)
        self.d.cor_get(a.ctypes.data)
        nm = cor_syms.name
        out = []
        for k, pc, ra, addr, val, reg, poll, sp in a[:n].tolist():
            r = f"object {(addr - OBJ) // OBJ_SIZE} +{(addr - OBJ) % OBJ_SIZE:x}" if 10000 <= reg < 10152 else self.region(reg)
            out.append(dict(kind=chr(k), pc=nm(pc), pcx=f"{pc:08x}", ra=nm(ra), addr=f"{addr:08x}", to=r, val=f"{val:08x}",
                            poll=poll, sp=f"{sp:08x}"))
        return out

    def watch(self, reset=True):
        a = np.zeros(4 * len(WATCH), np.int64)
        self.d.cor_watch_get(a.ctypes.data, int(reset))
        return {nm: a[4 * i:4 * i + 4].tolist() for i, (nm, _) in enumerate(WATCH)}

    # states with the region labels (search only)
    def snap(self):
        r = np.zeros(0x100000, np.uint16)
        self.d.cor_regions(r.ctypes.data)
        return self.save(), r, self.sites()

    def back(self, s):
        self.load(s[0])
        self.d.cor_set_regions(s[1].ctypes.data)
        self.d.cor_set_sites(s[2].ctypes.data, len(s[2]))


def dump(path, obj): path.write_bytes(zlib.compress(pickle.dumps(obj), 1))
def read(path): return pickle.loads(zlib.decompress(path.read_bytes()))


def group(ev):
    """Count events by (kind, function, region)."""
    c = collections.Counter()
    first = {}
    for e in ev:
        k = (e["kind"], e["pc"], e["to"] if e["kind"] in "NTC" else e["addr"][:5] if e["kind"] in "WR" else "")
        c[k] += 1
        first.setdefault(k, e)
    return c, first
