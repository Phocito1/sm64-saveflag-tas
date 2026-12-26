"""S-20 step 1: lists of copies to force. python scripts/pc_list1.py  -> runs/pc/list.a.json (small first look), list.b.json (all 512 sources at the useful places)"""
import json, pathlib, random
O = pathlib.Path(__file__).resolve().parents[1] / "runs/pc"; rng = random.Random(1)
M = [0x10B0, 0x1128, 0x1148, 0x1218, 0x1258, 0x1290, 0x12D0, 0x1448, 0x14B0, 0x1620, 0x18B8, 0x1BD8, 0x1EA8, 0x1EC8, 0x1F10, 0x1F38, 0x1F60]
a = [(0x32D588, s, 1) for s in rng.sample(range(0x1080, 0x2000, 8), 14)] + [(0x32D588, s, 0x41) for s in rng.sample(range(0x1080, 0x2000, 8), 6)]
a += [(0x32D578, s, L) for s in M for L in (0x11, 0x41)] + [(0x32D578, s, L) for s in M[::4] for L in (0x19, 0x81, 0xC1, 0x101, 0x801, 0x1001)]
rng.shuffle(a); json.dump(a, open(O / "list.a.json", "w"))
b = [(T, s, L) for s in range(0x1000, 0x2000, 8) for T, L in ((0x32D588, 1), (0x32D588, 0x41), (0x32D580, 0x41), (0x32D578, 0x11), (0x32D578, 0x41), (0x32D570, 0x41), (0x32D568, 0x41), (0x32D560, 0x41), (0x32D548, 0x41))]
rng.shuffle(b); json.dump(b, open(O / "list.b.json", "w")); print(len(a), len(b))
