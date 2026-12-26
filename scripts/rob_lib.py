"""S-03: helper for the instrumented build external/n64headless_rob (event log, timing knobs). RESEARCH ONLY: this is not the build of the run.
Setups: rr = both recompilers (our run's setting), ii = both interpreters, ri = CPU recompiler + RSP interpreter, ir = CPU interpreter + RSP recompiler.
Knobs after a colon: rr:j=512 (clocks between CPU and RSP/AI steps, ares default 4096), p= extra clocks per PI DMA, s= extra clocks per SP DMA row, a=1 exact AI_LEN reads."""
import ctypes as C
import pathlib
import sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import n64  # noqa: E402
from n64 import N64, sym  # noqa: E402

BUILDS = {"rob": ROOT / "external/n64headless_rob/libn64.dll", "vk": ROOT / "external/n64headless_vk/libn64.dll"}
KNOB = {"j": 0, "p": 1, "s": 2, "a": 3}
HEAD, R = 2249, 0x00100000


def console(setup="rr", build="rob", log=True):
    n64.DLL = BUILDS[build]
    mode, _, kn = setup.partition(":")
    m = N64(recompiler=mode != "ii")
    if mode in ("ri", "ir"):
        m.recompiler(mode[0] == "r", mode[1] == "r")
    if build == "rob":
        d = m.d
        d.n64_rob_knob.argtypes = [C.c_int, C.c_longlong]
        d.n64_rob_count.restype = C.c_uint32
        d.n64_rob_time.restype = C.c_uint64
        for q in filter(None, kn.split(",")):
            k, v = q.split("=")
            d.n64_rob_knob(KNOB[k], int(v))
        d.n64_rob_log(int(log))
    return m


def events(m):
    """[(kind, time in 187.5 MHz clocks, a, b, c)]  kind 1 RSP start (task, type, list) 2 RSP end 3 PI DMA (rom, ram, len - 1) 4 AI buffer (address, bytes, queued) 5 AI length read (bytes left, queued)"""
    n = m.d.n64_rob_count()
    b = (C.c_uint32 * (6 * max(n, 1)))()
    m.d.n64_rob_get(b)
    m.d.n64_rob_log(1)
    return [(b[6 * i], b[6 * i + 1] | b[6 * i + 2] << 32, b[6 * i + 3], b[6 * i + 4], b[6 * i + 5]) for i in range(n)]
