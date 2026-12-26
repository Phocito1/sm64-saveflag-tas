"""S-14: exact model of the audio buffer sizes since the last time the sound ran dry (level load), and what the free phase does to them."""
import json, sys, collections
T=544
def load(f):
    r=json.load(open(f)); ev=[(s[0],s[1],s[2]|s[3]<<32,s[5] if s[1]==4 else s[4]) for s in r["sizes"] if s[1] in (4,5)]
    tot=0; C=[]; W=[]
    for vi,k,t,a in ev:
        if k==4: tot+=a//4; W.append((vi,t,a//4))
        else: C.append((vi,t,tot-a//4,a//4,tot))
    return r,C,W
def model(Cs,hist,tot):
    q=list(hist); out=[]
    for c in Cs:
        rem=max(0,tot-c); rem-=rem%2; tot+=q.pop(0)
        s=min(max(((T-rem+64)&~15)+16,T-16),T+16); q.append(s); out.append(s)
    return out
if __name__=="__main__":
    for f in sys.argv[1:]:
        r,C,W=load(f); g=r["glitch"]
        dry=[i for i,x in enumerate(C) if x[3]==0 and x[0]<g]; i0=dry[-1]+1
        i1=max(i for i,x in enumerate(C) if x[0]<=g)
        w={id(0):0}; sent=[x[2] for x in W]
        # reads and writes alternate one to one after boot: write number = read number + shift
        shift=len([1 for x in W if x[1]<C[i0][1]])
        real=sent[shift+2:]
        Cs=[x[2] for x in C[i0:i1+1]]
        m=model(Cs,sent[shift:shift+2],C[i0][4])
        n=min(len(m),len(real)); ok=sum(a==b for a,b in zip(m,real))
        print(f,"glitch",g,"last dry VI",C[i0-1][0],"reads",len(Cs),"model right",ok,"of",n)
        print("  clocks per VI",(C[i1][1]-C[i0][1])/(C[i1][0]-C[i0][0]),"played per VI",(Cs[-1]-Cs[0])/(C[i1][0]-C[i0][0]),"last 12 sizes",m[-12:],"sum",sum(m))
        lat=[(x[1]-C[i0][1])-(x[0]-C[i0][0])*3134084.0 for x in C[i0:i1+1]]; print("  read time after the VI grid, us, tail:",[round(v/187.5) for v in lat[-24:]],"range",round(min(lat)/187.5),round(max(lat)/187.5))

