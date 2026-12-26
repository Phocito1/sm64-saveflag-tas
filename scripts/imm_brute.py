"""RESEARCH ONLY, offline (L1/L2: the handler pixel and the address pair are forced, everything else is a natural input-only derail with real
pictures). Every RDRAM address as microcode source or as list pointer: how many start the ending?

    python scripts/imm_brute.py build
    python scripts/imm_brute.py run <out_dir> <workers> <limit> <mode> <cap> [cap ...]      cap = name_n of runs/imm_caps, e.g. vc11_0
"""
import json
import pathlib
import struct
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXE = ROOT / "external/imm/brute.exe"
CAPS = ROOT / "runs/imm_caps"


def build():
    import os
    env = dict(os.environ, PATH=r"C:\data\N64\external\msys\msys64\ucrt64\bin;" + os.environ["PATH"])
    r = subprocess.run([r"C:\data\N64\external\msys\msys64\ucrt64\bin\clang++.exe", "-O3", "-march=native", "-std=c++20", "-static", "-o", str(EXE), str(ROOT / "scripts/imm/brute.cpp")], env=env,
                       capture_output=True, text=True)
    print("build", r.returncode, r.stderr[-1500:])


def state(cap, path):
    """Apply the long read and step to the moment before `jr`: DMEM = natural picture row."""
    from rsp_sim import Sim
    cap, _, end_at = cap.partition("@")              # vc04_0@1d2a40 = same picture, other list end (row)
    name, n = cap.rsplit("_", 1)
    c = json.load(open(CAPS / f"{name}.json"))["caps"][int(n)]
    ram = (CAPS / f"{cap}.ram").read_bytes()
    if end_at:
        c["regs"][2] = c["regs"][28] = int(end_at, 16)
    s = Sim(ram, bytes.fromhex(c["imem"]), c["regs"], 400)
    s.d[:] = bytes.fromhex(c["dmem"])
    s.sp, s.dr = c["regs"][1] & 0x1FF8, c["regs"][2] & 0xFFFFF8
    # run until the dispatch jump at 0x10c
    pc = c["pc"]
    import types
    s.limit = 1
    orig = s.run

    def step_to(pc, stop):
        s.limit = 200
        im = bytes(s.im)
        s.im[stop:stop + 4] = (13).to_bytes(4, "big")      # a break in the scratch copy only
        why = orig(pc)
        s.im[:] = im
        return why
    why = step_to(pc, 0x10C)
    assert why[:2] == ("BREAK", 0x10C), why
    r = list(s.r)
    lines = s.dma[0]
    end = lines[1] + (lines[3] + lines[5]) * lines[4] + lines[3]
    path.write_bytes(bytes(s.d) + bytes(s.im) + struct.pack("<35I", *r, lines[2], end & 0xFFFFFF, r[1]))
    return s, r


if __name__ == "__main__":
    if sys.argv[1] == "build":
        build()
    else:
        out, n, limit, mode, caps = pathlib.Path(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5], sys.argv[6:]
        out.mkdir(parents=True, exist_ok=True)
        total = {"code8": (0, 0x400000), "list": (0, 0x400000), "codes": (0, 0x10000), "codec": (0x0C0000, 0x100000)}[mode]
        jobs, running, t0 = [], [], time.time()
        for cap in caps:
            sb = out / f"{cap}.state"
            s, r = state(cap, sb)
            print(cap, "natural command", s.d[0x380:0x388].hex(), "r1", hex(r[1]), "natural target", hex(r[2] & 0xFFF), flush=True)
            k = 16
            w = (total[1] - total[0]) // k
            for i in range(k):
                lo = total[0] + i * w
                f = out / f"{mode}_{cap}_{i:02d}.txt"
                if not (f.exists() and "TALLY" in f.read_text()):
                    jobs.append([str(EXE), str(CAPS / f"{cap.split('@')[0]}.ram"), str(sb), mode, hex(lo), hex(lo + w), limit, str(f)])
        while jobs or running:
            while jobs and len(running) < n:
                running.append(subprocess.Popen(jobs.pop(0)))
            running.pop(0).wait()
        for cap in caps:
            tot, hits = {}, []
            for f in sorted(out.glob(f"{mode}_{cap}_*.txt")):
                for ln in f.read_text().splitlines():
                    if ln.startswith("TALLY"):
                        for kv in ln.split(" | ")[1:]:
                            a, b = kv.rsplit(" ", 1)
                            tot[a] = tot.get(a, 0) + int(b)
                    else:
                        hits.append(ln)
            print("RESULT", mode, cap, tot)
            for h in hits[:25]:
                print("   ", h[:260])
        print("seconds", round(time.time() - t0))

