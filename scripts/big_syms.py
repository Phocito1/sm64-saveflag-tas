from n64 import symbols
s=sorted((v,k) for k,v in symbols().items() if 0x80000000<=v<0x80400000)
import sys
lo,hi=int(sys.argv[1],16),int(sys.argv[2],16)
for v,k in s:
    if lo<=v&0xffffff<hi: print(hex(v),k)
