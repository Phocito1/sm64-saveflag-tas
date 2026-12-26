"""Turn the raw RGB32 pictures of dec.exe into PNG and delete the raw files.   python scripts/video/raw2png.py <file.raw> ..."""
import pathlib
import sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from rsp_vk import png  # noqa: E402
for f in sys.argv[1:]:
    b = np.fromfile(f, np.uint8)
    W, H = (1440, 1080) if b.size >= 1440 * 1080 * 4 else (960, 720)
    b = b[: b.size // (W * 4) * W * 4].reshape(-1, W, 4)[:H]
    png(f[:-4] + ".png", W, b.shape[0], b[:, :, 2::-1].tobytes())
    pathlib.Path(f).unlink()
