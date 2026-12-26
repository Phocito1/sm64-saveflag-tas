"""S-11: import FIRST. Every console of this process runs with both interpreters and audio lengths in steps of 8 bytes ("ii8", research core external/n64headless_xr, knob a=2).
SS_SET=ii keeps exact ares lengths (a=0). Two copies of the same DLL, because one process holds two consoles."""
import ctypes, os
import n64
_old = n64.N64.__init__
_n = [0]
MODE = os.environ.get("SS_SET", "ii8")
def _init(self, *a, **k):
    keep = n64.DLL
    n64.DLL = n64.ROOT / ("external/ss/xr_%s.dll" % "ab"[_n[0] % 2]); _n[0] += 1
    k["recompiler"] = False
    _old(self, *a, **k); n64.DLL = keep
    if MODE == "ii8": self.d.n64_rob_knob(ctypes.c_int(3), ctypes.c_longlong(2))
    self.d.n64_rob_log(0)
_load = n64.N64.load
def load(self, st):
    _load(self, st); self.d.n64_rob_reset()
n64.N64.__init__, n64.N64.load = _init, load
