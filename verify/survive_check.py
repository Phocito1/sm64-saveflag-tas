"""Read-only: replay a movie from power-on on the real-picture build, hold R afterwards, and see whether the game goes on.

    python verify/survive_check.py <movie.json> <log.txt> [vis_after]
Uses its own loader for the DLL: no write, state or register call is made. No CPU or RSP hooks, recompilers on.
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import n64  # noqa: E402

n64.DLL = ROOT / "external/n64headless_vk/libn64.dll"
from tas import Tas  # noqa: E402

movie, out = sys.argv[1], open(sys.argv[2], "w")
after = int(sys.argv[3]) if len(sys.argv) > 3 else 900
e = Tas.load_movie(movie)
m = n64.N64()
m.movie(e + [0x00100000] * 4000)
M, T = n64.sym("gMarioStates"), n64.sym("gGlobalTimer")
odd, first, frozen, last, worst, tasks = 0, None, 0, -1, 0, set()
while m.polls < len(e) - 80:
    m.frame()
m.dma_log(True)
end = None
while True:
    m.frame()
    for d in m.dma_log(True):
        if d[4]:
            odd += 1
            tasks.add(d[7])
            first = first or (m.vi, m.polls)
    t = m.u32(T)
    frozen = frozen + 1 if t == last else 0
    worst = max(worst, frozen)
    last = t
    if end is None and m.polls >= len(e):
        end = m.vi
    if frozen > 120 or end and m.vi > end + after:
        break
w, h, px = m.image()
print(f"{pathlib.Path(movie).name}: movie {len(e)} polls, sound mode {m.u8(n64.sym('gSoundMode'))}, counted DMAs {odd} in tasks "
      f"{sorted(tasks)}, first at (vi, poll) {first}; end vi {m.vi} poll {m.polls} timer {t} longest stall {worst} VIs "
      f"{'FROZEN' if frozen > 120 else 'RUNNING'} level {m.s16(n64.sym('gCurrLevelNum'))} act {m.u32(M + 12):08x} image {w}x{h} "
      f"colours {len(set(px[i:i + 4] for i in range(0, len(px), 404)))}", file=out)
