"""Skeptic review of S-08, S-09: writes the input lists to play (runs/xr_review/lists) and the stereo control of each. No emulator."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import m64lib
from pair_verify import entries
D = ROOT / "runs/xr_review/lists"
hs, st = entries([], "headset"), entries([], "stereo12")
R = 0x00100000


def load(f):
    j = json.load(open(ROOT / f))
    if "input" in j:
        return [int(v, 16) for v in j["input"]]
    t = [int(v, 16) for v in j["tail"]]
    if "/xh/" in f:
        h = [int(v, 16) for v in json.load(open(ROOT / j.get("head", "runs/su/prefix_best.json")))["input"]]
        return h + t
    return m64lib.headset()[:2249] + t


for name, f in dict(v3="runs/final/saveflag_run_v3_checked.json", xh1="runs/saveflag_run_xh_1.json", ac1="runs/saveflag_run_ac_1.json", ac2="runs/saveflag_run_ac_2.json", exit="runs/s07/exit_best.json", xhkey="runs/xh/key_1.json",
                    xh3012="runs/xh/po/hits.2.3012_0.json", xh8013="runs/xh/po/hits.2.8013_1.json", xh5001="runs/xh/po/hits.2.5001_0.json", xh12714="runs/xh/po/hits.1.12714_0.json", h132="runs/ac/po/h132_0.json").items():
    e = load(f)
    (D / f"{name}.json").write_text(json.dumps(dict(input=[f"{v:08x}" for v in e])))
    same = next((i for i in range(len(hs)) if i < len(e) and e[i] != hs[i]), None)
    # control: only the menu polls that choose the sound mode are changed
    k = next(i for i in range(len(st)) if e[i] != st[i])
    ok = e[:151] == st[:151] and e[151:182] == hs[151:182]
    c = e[:151] + st[151:182] + e[182:]
    if ok:
        (D / f"{name}_st.json").write_text(json.dumps(dict(input=[f"{v:08x}" for v in c])))
    print(name, len(e), "first poll different from the headset movie", same, "| control made" if ok else "| OTHER MENU, first different from stereo menu %d" % k, "polls changed", sum(a != b for a, b in zip(e, c)))
print("tail of xh1 = key_1?", load("runs/saveflag_run_xh_1.json")[:2307] == load("runs/xh/key_1.json"), " key_1 = hits.2.3012_0?", load("runs/xh/key_1.json") == load("runs/xh/po/hits.2.3012_0.json"))

