"""S-20 (track COPY): the pixel model of the program copy, picture sources. No emulator, no RSP state."""
import collections, ctypes as C, glob, json, os, pathlib, sys, zlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; D = ROOT / "runs/pc"; D.mkdir(exist_ok=True)
_d = C.CDLL(str(ROOT / "external/pc/pc_scan.dll"))
ENDS = list(range(0x1D1A00, 0x1D2600, 8)) + list(range(0x1D4F00, 0x1D5900, 8))
FIELDS = "pic E T src L h w0 w1".split()


def one(strip, row0, E):
    """-> dict of the copy for this picture strip and list end, or None"""
    o = (C.c_uint32 * 8)(); k = _d.pc_one(strip, row0, len(strip), E, o)
    return dict(zip(FIELDS, o)) if k > 0 else None


def scan(strips, row0, ends=ENDS, threads=4, mx=4000000):
    """strips: list of equal length byte strings -> (array n x 8, handler histogram, rows)"""
    n = len(strips[0]); o = np.zeros((mx, 8), "<u4"); h, t = np.zeros(4096, "<u8"), np.zeros(8, "<u8")
    k = _d.pc_scan(b"".join(strips), len(strips), row0, n, (C.c_uint32 * len(ends))(*ends), len(ends), o.ctypes.data_as(C.c_void_p), mx, h.ctypes.data_as(C.c_void_p), t.ctypes.data_as(C.c_void_p), threads)
    assert k <= mx, k
    return o[:k].copy(), h, int(t[0])


def shape(L):
    """(rows, bytes per row) of a length halfword"""
    v = L - 1; return (v >> 12) + 1, (v & 0xFF8) + 8


def px(E, dm):
    """picture place (line, x) of a DMEM address for a list end"""
    o = E + 0x1FD808 + ((dm - 0x380) & 0xFFF) - 0x3B5000; return o // 640, o % 640 // 2


def cm_ends():
    """list ends seen in cm at phase 0: {family: Counter}"""
    out = collections.defaultdict(collections.Counter)
    for g in glob.glob(str(ROOT / "runs/cs/joint/cm*.jsonl")):
        s = os.path.basename(g).split(".")[0]
        for l in open(g):
            if l.endswith("\n"):
                for e, *_ in json.loads(l)["s"]: out[s][e] += 1
    return out
