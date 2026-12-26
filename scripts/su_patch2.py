"""S-05: import this BEFORE fast_lib, pair_gen, pair_farm or fast_farm code: the head with the new menu AND the earlier long jump chain (environment SU_BASE, default runs/su/prefix_best.json).
The planners then use his place, facing, speed and camera of that head. Plans made for the old head do not fit; make new ones with su_short2.py."""
import json
import os
import su_patch
ROOT = su_patch.ROOT
B = json.load(open(ROOT / os.environ.get("SU_BASE", "runs/su/prefix_best.json")))
E = [int(v, 16) for v in B["input"]]
import m64lib  # noqa: E402
m64lib.headset = lambda *a, **k: E + [0] * 40
import mov_vc_solve as S  # noqa: E402
import mov_vc_farm as F  # noqa: E402
TOP = -774.0


def jumps(p):
    return list(range(B["base"] + 1, p + 1, 2))


def height(q):
    """Elevator top at movie poll q."""
    return min(B["height0"] + 10 * (q - B["base"]), TOP)


F.BASE, F.V0, F.jumps = B["base"], B["v0"], jumps
for m in (S, F):
    m.START, m.YAW0, m.CAM = tuple(B["start"]), B["yaw0"], tuple(B["cam"])

