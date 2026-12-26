"""S-11: write the run list from the best end of ss_fight2.py (SS_TAG).  python scripts/ss_make2.py <tag> <hit id> <out json> [index]"""
import json, pickle, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]; b = pickle.load(open(R / f"runs/ss/{sys.argv[1]}7.best.pkl", "rb"))[int(sys.argv[4]) if len(sys.argv) > 4 else 0]
q = [f"{v:08x}" for v in b["inp"]]
while q[-1] == "00000000": q.pop()
json.dump(dict(note="S-11: stage select opened by the headset audio glitch (controller input only), Bowser 3 chosen from it", hit=sys.argv[2], rom_sha1="9bef1128717f958171a4afac3ed78ee2bb4e86ce", input=q), open(sys.argv[3], "w")); print("polls", len(q), "state play: VI", b["vi"], "poll", b["poll"])
