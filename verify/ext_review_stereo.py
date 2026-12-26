"""Control movies: the same full input with only the options-menu polls 151 to 181 changed, so the sound mode stays stereo.
    python verify/ext_review_stereo.py <in movie> <out movie>        prints how many polls differ"""
import json
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
from pair_verify import entries  # noqa: E402
j = json.load(open(sys.argv[1]))
e = [int(v, 16) for v in j["input"]]
s = entries([], "stereo12")
f = e[:]
f[151:182] = s[151:182]
j.update(input=[f"{v:08x}" for v in f], note="stereo control")
pathlib.Path(sys.argv[2]).write_text(json.dumps(j))
d = [i for i in range(len(e)) if e[i] != f[i]]
print("polls changed", len(d), d[0], d[-1], "first 151 polls equal the menu list", e[:151] == s[:151])
