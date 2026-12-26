import json, sys, collections
K={1:"odd jump target",2:"reserved scalar op",3:"reserved vector op",4:"DMEM access inside DMA read in flight",5:"DMEM addr > 0xfff",6:"DMA length written while one pending",7:"DP reg write",8:"SP status/sema write",9:"DMA row >= 4MB",10:"branch in delay slot",11:"IMEM load",12:"BREAK",14:"DMA rows+gap",17:"DP reg read",18:"DMEM store inside DMA write in flight",19:"DMA wraps DMEM end"}
for f in sys.argv[1:]:
    r=json.load(open(f)); print("=====",f,"tasks",r["tasks"]); 
    st={}
    for s in r["sizes"]:
        vi,k,lo,hi,a,b,c=s; t=lo|hi<<32
        if k==1: st[a]=[vi,t,None,b,c]
        if k==2 and a in st: st[a][2]=t
    odd=collections.defaultdict(list)
    for t,k,pc,a,b,n in r["odd"]: odd[t].append((k,pc,a,b,n))
    base=set((k,pc) for t in odd if st.get(t,[0]*5)[3]==2 and st[t][0]<r["glitch"]-1 for k,pc,*_ in odd[t])
    print("normal audio tasks show:",sorted((K[k],hex(pc)) for k,pc in base))
    for t in sorted(odd):
        s=st.get(t)
        if not s or s[0]<r["glitch"]-1 or s[0]>r["glitch"]+4: continue
        d=(s[2]-s[1])/187500 if s[2] else None
        print(" task",t,"vi",s[0],"type",s[3],"ms",d and round(d,3))
        if s[3]==1: 
            continue
        for k,pc,a,b,n in odd[t]:
            if (k,pc) in base and k not in (7,1): continue
            print("    ",K[k],"pc",hex(pc),"a",hex(a),"b",hex(b),"x",n)
    print(" writes",r["writes"])
