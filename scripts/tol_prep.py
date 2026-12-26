"""Offline preparation for scripts/tol/pics.cpp: writes the captured first derailed audio tasks (runs/smp/grab_*.pkl, natural triggers) and all
distinct natural pictures (lines 158 to 195 of framebuffer 1, runs/rsp_vc_farm.jsonl.*) as flat binaries. Read-only for the game."""
import glob
import json
import pickle
import struct
import zlib

from smp_lib import ROOT

o = ROOT / "runs/tol"
seen, pics = set(), []
for f in sorted(glob.glob(str(ROOT / "runs/rsp_vc_farm.jsonl.*"))):
    for line in open(f):
        p = zlib.decompress(bytes.fromhex(json.loads(line)["pic"]))
        if len(p) == 640 * 38 and p not in seen:
            seen.add(p)
            pics.append(p)
open(o / "pics.bin", "wb").write(struct.pack("<I", len(pics)) + b"".join(pics))
tasks, names = [], []
for f in sorted(glob.glob(str(ROOT / "runs/smp/grab_*.pkl"))):
    for c in pickle.load(open(f, "rb")):
        if c["name"] in names:
            continue
        names.append(c["name"])
        tasks.append(struct.pack("<II", *c["list"]) + zlib.decompress(c["ram"]) + c["dmem"] + c["imem"])
open(o / "tasks.bin", "wb").write(struct.pack("<I", len(tasks)) + b"".join(tasks))
print(len(pics), "pictures", len(tasks), "tasks", names)
