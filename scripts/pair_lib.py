"""N-06: Python side of scripts/pair_eval.cpp. Records come from pair_run.py (power-on runs).  f(picture, sound) = the first derailed audio task."""
import ctypes as C
import hashlib
import pathlib
import pickle
from pair_model import start, writes, FB1, FBN
ROOT = pathlib.Path(__file__).resolve().parents[1]
DLL = "external/pair/pair_eval.dll"
KEY = (0x2076F0, 0x207708)


class Eval:
    def __init__(self):
        d = self.d = C.CDLL(str(ROOT / DLL))
        d.pe_poke.argtypes = [C.c_int, C.c_int, C.c_uint32, C.c_int, C.c_int]

    def add(self, ram, dm, im):
        return self.d.pe_add(ram, dm, im)

    def info(self, i):
        o = (C.c_uint64 * 3)()
        self.d.pe_info(i, o)
        return o[0], f"{o[1]:016x}"

    def eval(self, i, fb):
        """(writes [(address, bytes, rows - 1)], stop, skipped vector ops)"""
        o, k = (C.c_uint32 * 5000)(), (C.c_uint32 * 3)()
        n = self.d.pe_eval(i, fb, o, 1000, k)
        return [(o[5 * j], o[5 * j + 1], o[5 * j + 2]) for j in range(n)], k[0], k[1]

    def scan(self, ids, fbs, lo=KEY[0], hi=KEY[1], threads=6, most=100000, mask=0xFFFFFF):
        o, t = (C.c_uint32 * (6 * most))(), (C.c_uint64 * 3)()
        n = self.d.pe_scan((C.c_int * len(ids))(*ids), len(ids), b"".join(fbs), len(fbs), lo, hi, o, most, threads, t, mask)
        return [tuple(o[6 * j:6 * j + 6]) for j in range(min(n, most))], list(t)


    def ends(self, ids, fbs, elo, ehi, lo=KEY[0], hi=KEY[1], threads=6, most=200000, mask=0xFFFFFF):
        o, t = (C.c_uint32 * (7 * most))(), (C.c_uint64 * 3)()
        n = self.d.pe_ends((C.c_int * len(ids))(*ids), len(ids), b"".join(fbs), len(fbs), elo, ehi, lo, hi, mask, o, most, threads, t)
        return [tuple(o[7 * j:7 * j + 7]) for j in range(min(n, most))], list(t)


def real(rec):
    """What ares did: (list end or None, writes of the first derailed task)."""
    return writes([x for x in rec["pre"]["dma"] if x[1:3] != (0x364C20, 0xFC0) and x[1:3] != (0x32B260, 0x1000)])


class Rec:
    """A record with its picture and, when the task reaches the list-end read, its sound state in the DLL."""
    def __init__(self, ev, path):
        r = pickle.load(open(path, "rb"))
        self.name, self.derail, self.id = r["name"], r["derail"], -1
        self.later, self.frozen = r["later"], r["frozen"]
        if not self.derail:
            return
        ram, d, im, self.lst = start(r)
        self.vi = r["pre"]["vi"]
        self.fb = ram[FB1:FB1 + FBN]
        self.pic = hashlib.md5(self.fb[640 * 158:640 * 196]).hexdigest()[:8]
        self.id = ev.add(ram, d, im)
        self.end, self.snd = ev.info(self.id) if self.id >= 0 else (None, None)
        self.rend, self.rwr = real(r)


def load(ev, d):
    return {f.stem: Rec(ev, f) for f in sorted(pathlib.Path(d).glob("*.pkl"), key=lambda q: q.stem)}
