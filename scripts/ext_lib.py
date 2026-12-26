"""N-08: store/load/call watch, our own build (external/n64headless_ext, sources scripts/ext).

Adds to cor_lib:  event D = a load that a known (pc, caller) pair makes from a region it never read before (an index or pointer that went elsewhere)
                  event F = a float to integer conversion of a value beyond +-32768 at a code address where that was not seen before
                  fmax()  = largest value per conversion instruction
Observation only.
"""
import numpy as np

import cor_lib
import n64

n64.DLL = n64.ROOT / "external/n64headless_ext/build/libn64.dll"
cor_lib.KIND["D"], cor_lib.KIND["F"] = "load from a new region", "wide float to integer"
from cor_lib import Cor, dump, read  # noqa: E402,F401
from cor_syms import addr, name  # noqa: E402,F401
from n64 import sym  # noqa: E402,F401

RUNS = n64.ROOT / "runs/ext"
KEYS = RUNS / "keys_movie.npy"
MARIO = sym("gMarioStates")


class Ext(Cor):
    def fmax(self):
        a = np.zeros(0x100000, np.float32)
        self.d.cor_fmax(a.ctypes.data_as(cor_lib.C.c_void_p))
        return {0x80000000 + 4 * int(i): float(a[i]) for i in np.nonzero(a)[0]}

    def mario(self):
        return [self.f32(MARIO + o) for o in (0x3C, 0x40, 0x44, 0x54)]
