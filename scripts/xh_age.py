import json, random, struct, sys
import xh_lib as H
from xh_lib import L, D, HEAD, FAR, sym, R
from xh_why import notes
w=H.World(); rng=random.Random(5)
j=[json.loads(l) for l in open("runs/xh/calib.1.900.jsonl")][0]
p=w.plain; tail=j["tail"]
st=w.tail_state(tail,40); p.load(st); p.movie(w.inputs(tail)+[R]*200)
SB=sym("sSoundBanks") if "sSoundBanks" in __import__("n64").symbols() else None
print("SB",SB)
while p.vi<4997:
    p.frame()
    ram=p.rdram(); T=p.u32(sym("gGlobalTimer"))
    seq=sym("gSequencePlayers"); s=ram[seq&0xffffff:][:0x140]; s2=ram[(seq&0xffffff)+0x140*2:][:0x140]
    o=[]
    for i,h in notes(ram):
        r=bytes.fromhex(h); u=lambda a:int.from_bytes(r[a:a+2],"big")
        if u(0xc)>0 or u(0xe)>0:
            if r[0x24:0x28].hex() in("801f42b0",) or u(0xe)>0x2000 or u(0xc)>0x2000: o.append((i,hex(r[0]),struct.unpack_from(">i",r,0x14)[0],r[0x24:0x28].hex()[3:],hex(u(0xc)),hex(u(0xe)),hex(u(0x10)),hex(u(0x12)), round(struct.unpack_from(">f",r,0x38)[0],2)))
    print(p.vi,p.polls,"T",T,"af",p.u32(sym("gAudioFrameCount")),"tempo",int.from_bytes(s2[0xa:0xc],"big"),int.from_bytes(s2[0xc:0xe],"big"),o)
