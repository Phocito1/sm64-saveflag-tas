"""S-08: is the written save block a run of picture pixels? L2/L4 data of the first hits, no emulator state changed."""
import glob, json
import numpy as np
import xh_lib as H
from xh_lib import L, D, HEAD, R
w = H.Exit(); m = w.m
for g in glob.glob(str(D / f"hits.{H.TAG}.*.jsonl")):
    for l in open(g):
        j = json.loads(l)
        m.load(w.tail_state(j["tail"], 40)); m.movie(w.inputs(j["tail"]) + [R] * 300)
        while m.vi < 4993: m.frame()
        fb = m.rdram(L.FB1, L.FBN)
        b = bytes.fromhex(j["save"])
        for n in (8, 12, 16, 24, 40, 48):
            i, o = -1, []
            while (i := fb.find(b[8:8 + n], i + 1)) >= 0: o.append((i // 640, i % 640 // 2, i % 8))
            print(j["pic"], j["end"], j["flags"], "first", n, "bytes at (line, pixel, byte mod 8)", len(o), o[:4])
        k = int(j["end"], 16) + 0x1FD808 - L.FB1
        print("   row read starts at line", k / 640)
