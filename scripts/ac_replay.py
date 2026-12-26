"""S-09: verify/replay_inputonly.py with both interpreters switched on; nothing else is changed (every memory write, state and hook stays blocked).  python scripts/ac_replay.py <movie.json> <log.txt> <picture prefix or -> [stereo] [cpuint|rspint|rr] [exp]"""
import json, pathlib, sys, tempfile, os
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "verify")]
import n64
if "exp" in sys.argv:                     # 8 MB Expansion Pak
    n64.N64.__init__.__defaults__ = n64.N64.__init__.__defaults__[:-2] + (True, True)
mode = [a for a in sys.argv if a in ("cpuint", "rspint", "rr")]
if not mode:
    n64.N64.__init__.__defaults__ = n64.N64.__init__.__defaults__[:-1] + (False,)
elif mode[0] != "rr":
    old = n64.N64.__init__
    def init(self, *a, **k):
        old(self, *a, **k); self.recompiler(mode[0] != "cpuint", mode[0] != "rspint")
    n64.N64.__init__ = init
if "stereo" in sys.argv:
    from pair_verify import entries
    d = json.load(open(sys.argv[1])); s = entries([], "stereo12"); e = d["input"]
    assert all(int(e[i], 16) == s[i] for i in range(151))
    n = sum(int(e[i], 16) != s[i] for i in range(151, 182)); e[151:182] = [f"{v:08x}" for v in s[151:182]]
    f = pathlib.Path(sys.argv[2]).with_suffix(".stereo.json"); json.dump(d, open(f, "w")); sys.argv[1] = str(f); print("menu polls changed", n)
sys.argv = [sys.argv[0]] + [a for a in sys.argv[1:] if a not in ("stereo", "cpuint", "rspint", "rr", "exp")]
exec(compile(open(ROOT / "verify/replay_inputonly.py").read(), str(ROOT / "verify/replay_inputonly.py"), "exec"), {"__file__": str(ROOT / "verify/replay_inputonly.py"), "__name__": "__main__"})
