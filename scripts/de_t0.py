import json,collections
ex=json.load(open(r"C:\data\N64\runs\bs\exec.json")); print(len(ex), hex(min(ex)), hex(max(ex)))
print([hex(a) for a in ex if 0x8037e1a0<=a<0x8037e2c4])
done=json.load(open(r"C:\data\N64\runs\bs\sweep.z1.0.prog")) if 0 else None
