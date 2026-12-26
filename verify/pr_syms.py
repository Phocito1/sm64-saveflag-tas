import sys; sys.path.insert(0,"scripts")
import n64
S=n64.symbols()
R=sorted((a,s) for s,a in S.items())
def show(lo,hi):
    for a,s in R:
        if lo<=a<hi: print(hex(a),s)
show(0x80206000,0x80208000); print(); show(0x8032c700,0x8032d5b0); print([ (hex(a),s) for a,s in R if a<=0x80006b18][-2:], [ (hex(a),s) for a,s in R if a<=0x80207398 and a>=0x80200000][-2:])
