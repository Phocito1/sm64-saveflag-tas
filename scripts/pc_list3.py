"""S-20 step 1: samples to learn the rule. python scripts/pc_list3.py -> runs/pc/list.e.json"""
import json, pathlib, random
O = pathlib.Path(__file__).resolve().parents[1] / "runs/pc"; rng = random.Random(3); d = []
src = [s for s in range(0x1000, 0x2000, 8)]
for T, L, n in ((0x32D568, 0x41, 60), (0x32D570, 0x41, 60), (0x32D578, 0x41, 60), (0x32D580, 0x41, 60), (0x32D578, 0x11, 40), (0x32D580, 9, 40), (0x32D588, 0x41, 30), (0x32D588, 1, 15), (0x32C630, 0x5291, 60), (0x32CD68, 0x841, 60)):
    d += [(T, s, L) for s in rng.sample(src, n)]
rng.shuffle(d); json.dump(d, open(O / "list.e.json", "w")); print(len(d))
