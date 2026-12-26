"""Read-only: save RDRAM (CPU view) at polls relative to the Castle Grounds load.
    python verify/cam_dump.py stereo|headset <out_prefix> <rel_poll>..."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import m64lib  # noqa: E402
from n64 import N64  # noqa: E402

mode, prefix = sys.argv[1:3]
base = 171 if mode == "stereo" else 230
m = N64()
m.movie(m64lib.load() if mode == "stereo" else m64lib.headset())
for rel in map(int, sys.argv[3:]):
    while m.polls < base + rel:
        m.frame()
    pathlib.Path(f"{prefix}_{mode}_{rel}.bin").write_bytes(m.read(0x80200000, 0x190000))
