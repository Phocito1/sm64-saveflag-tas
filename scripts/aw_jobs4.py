"""S-04: which inputs right after the write make the third task harmless? One entry changed at poll 2311 or 2312, new sounds before the write, old route behind it. From power-on."""
import json
base = "runs/aw/t_0_2310.json"
E = dict(none=0x100000, CD=0x140000, CU=0x180000, CL=0x120000, CR=0x110000, A=0x80100000, B=0x40100000, Z=0x20100000, start=0x10100000, stick=0x1000B0, noR=0)
with open("runs/aw/j4.jsonl", "w") as f:
    for p in (2311, 2312):
        for n, v in E.items():
            if p == 2312 and n == "none":
                continue
            f.write(json.dumps(dict(name=f"p{p}_{n}", base=base, set={str(p): f"{v:08x}"})) + "\n")
