"""Write runs/pair_hit_<n>.json (full input from power-on) from a candidate tail.   pair_savehit.py <cand.json> <n> <note>"""
import json, sys, pathlib
sys.path.insert(0, r"C:\data\N64\scripts")
import m64lib
tail = json.load(open(sys.argv[1]))["tail"]; e = m64lib.headset()[:2249] + [int(v, 16) for v in tail]
p = pathlib.Path(rf"C:\data\N64\runs\pair_hit_{sys.argv[2]}.json")
p.write_text(json.dumps(dict(rom_sha1="9bef1128717f958171a4afac3ed78ee2bb4e86ce", start="power-on, blank EEPROM", unit="one u32 per controller poll: buttons<<16 | x<<8 | y",
    after="R (0x00100000) stays held after the last entry", polls=len(e), note=sys.argv[3], tail=tail, input=[f"{v:08x}" for v in e])))
print(p, len(e))
