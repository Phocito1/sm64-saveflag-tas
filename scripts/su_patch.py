"""S-05: import this BEFORE fast_lib, pair_gen, pair_farm or fast_farm code. It puts the shorter headset menu in front of the movie everywhere (movie poll q = poll q + 53, not + 59)."""
import pathlib
import sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "search")]
import m64lib  # noqa: E402
import su_lib  # noqa: E402
m64lib.headset = lambda *a, **k: su_lib.head()
import mov_vc_base  # noqa: E402
mov_vc_base.SHIFT = su_lib.SHIFT
import mov_vc_try  # noqa: E402
import mov_vc_farm  # noqa: E402
mov_vc_try.SHIFT = mov_vc_farm.SHIFT = su_lib.SHIFT
