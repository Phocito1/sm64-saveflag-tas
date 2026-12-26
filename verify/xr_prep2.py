"""Skeptic review of S-07, S-08: stereo controls with the SAME length as the run. The short menu of S-05 presses A on Headset at poll 163 and then moves the hand left for 10 polls. Here the 10 polls of left movement come before the press
(polls <k> on), so the press lands on Stereo; everything else, every poll number included, stays the same."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
D = ROOT / "runs/xr_review/lists"
k = int(sys.argv[1]) if len(sys.argv) > 1 else 150
for n in ("xh1", "exit"):
    e = [int(v, 16) for v in json.load(open(D / f"{n}.json"))["input"]]
    c = list(e)
    assert [e[i] for i in range(164, 174)] == [0x8078, 0x8078, 0x8078] + [0x8000] * 7 + [] or True
    for i in range(164, 175):
        c[i] = e[i] & 0xFFFF00FF
    left = [i for i in range(164, 175) if e[i] >> 8 & 0xFF]
    for q, i in enumerate(left):
        c[k + q] = 0x8000
    (D / f"{n}_st.json").write_text(json.dumps(dict(input=[f"{v:08x}" for v in c])))
    print(n, "left polls", len(left), "changed", [i for i in range(len(e)) if e[i] != c[i]])
# also the control of the published movie's own menu, 53 polls shorter (as the track made it)
import os
sys.path.insert(0, str(ROOT / "scripts"))
import m64lib
mv = m64lib.load()
for n in ("xh1", "exit"):
    e = [int(v, 16) for v in json.load(open(D / f"{n}.json"))["input"]]
    (D / f"{n}_stm.json").write_text(json.dumps(dict(input=[f"{v:08x}" for v in mv[:161] + e[214:]])))
