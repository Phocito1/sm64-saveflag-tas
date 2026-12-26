import json,sys
sys.path.insert(0,"scripts")
d=json.load(open("runs/pr_review/tr_deep0.json")); s=d["st"]
print({k:v for k,v in s.items() if k!="trail"}); 
for t in s["trail"][:75]: print(*t)
b=open("runs/pr_review/tr_deep0.json.mem","rb").read(); M=0x400000; pre,post,dm,im=b[:M],b[M:2*M],b[2*M:2*M+4096],b[2*M+4096:]
print(len(dm),len(im)); rom=open("roms/baserom.us.z64","rb").read()
print("imem==rom 80..EA0", im[0x80:0xEA0]==rom[0xE7740:0xE7740+0xE20], "EA0..1000 == rom", im[0xEA0:]==rom[0xE7740+0xE20:0xE7740+0xF80], "IMEM tail", im[0xEA0:0xF10].hex())
lo=[a for a in range(0,M,4) if pre[a:a+4]!=post[a:a+4]]; r=[a for a in lo if 0x2076c0<=a<0x208000]; print("changed around save", hex(min(r)),hex(max(r)))
R=0x1D1C18+0x1FD808; x=dict(cmd=0x380,handler=0xD4,seg=0x4A8,src=0x362,len=0x364)
for k,a in x.items():
    o=R+((a-0x380)&0xFFF); print(k,hex(a),dm[a:a+8].hex(),"RDRAM",hex(o),pre[o:o+8].hex(),post[o:o+8].hex(),"line",(o-0x3B5000)//640,"x",(o-0x3B5000)%640//2)
print("dmem == picture row", sum(dm[i]!=post[R+((i-0x380)&0xFFF)] for i in range(4096)),"bytes differ")
old=[0x10B0,0x1128,0x1148,0x1218,0x1258,0x1290,0x12D0,0x1448,0x14B0,0x1620,0x18B8,0x1BD8,0x1EA8,0x1EC8,0x1F10,0x1F38,0x1F60]
fit=[0x1000|o for o in range(0x80,0xFE8,8) if im[o+4]==0 and im[o+12]==0 and im[(o+20)&0xFFF]!=0]
print("real IMEM fits",len(fit),[hex(o) for o in fit]); print("in S-20 list but not real",[hex(o) for o in old if o not in fit]); print("real but not in list",[hex(o) for o in fit if o not in old])
