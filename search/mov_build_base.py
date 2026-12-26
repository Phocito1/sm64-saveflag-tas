"""Power-on to first control with headset on, with C-down held from the one frame where it presets the zoomed-out
camera (entry 228 of runs/castle_headset.json; see search/mov_zoom_probe.py). Input only.

    python search/mov_build_base.py <out name>
"""
import sys
from mov_common import *

mv = Tas.load_movie(ROOT / "runs/castle_headset.json")
t = Tas()
play(t, [v | (CD << 16 if 228 <= i < 428 else 0) for i, v in enumerate(mv)])
print(St(t), "camera flags", hex(t.m.u16(sym("gCameraMovementFlags"))))
t.save_movie(ROOT / f"runs/{sys.argv[1]}.json",
             note="power-on to first control, headset, C-down preset (H-0002, search/mov_build_base.py)")
