import json
d=json.load(open("runs/pr_review/tr_deep0.json")); s=d["st"]; t=s["trail"]; w=s["wr"][0]
print("wipe at",s["wipe"],"long read",s["long"],"write",s["wr"])
k=[x for x in t if x[0]<=w][-34:]
for x in k: print(*x)
print("after the write:"); 
for x in [x for x in t if x[0]>w][-8:]: print(*x)
b=open("runs/pr_review/tr_deep0.json.mem","rb").read(); M=0x400000; pre,post,dm,im=b[:M],b[M:2*M],b[2*M:2*M+4096],b[2*M+4096:]
R=0x1D1C18+0x1FD808; x=[i for i in range(4096) if dm[i]!=pre[R+((i-0x380)&0xFFF)]]; print("DMEM at the write vs picture row in memory before the frame:",len(x),"bytes differ",[hex(i) for i in x[:12]])
r=[a for a in range(0x207000,0x207D00,4) if pre[a:a+4]!=post[a:a+4]]; print("changed words 0x207000..0x207D00: first",hex(min(r)),"last",hex(max(r)),len(r)); print("outside the copy",[hex(a) for a in r if not 0x207398<=a<0x207be0][:20])
