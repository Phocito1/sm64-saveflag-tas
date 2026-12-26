import json,hashlib
def L(p): return [int(v,16) for v in json.load(open(p))["input"]]
run={n:L(p) for n,p in dict(run1="runs/stagesel_run_1.json",dir1="runs/stagesel_direct_1.json",end1="runs/stagesel_run_1_theend.json",run1st="runs/ss/stagesel_run_1_stereo.json",dir1st="runs/ss/stagesel_direct_1_stereo.json",end1st="runs/ss/stagesel_run_1_theend_stereo.json",v3="runs/final/saveflag_run_v3_checked.json",ac2="runs/final/saveflag_run_ac2_checked.json",rf1="runs/saveflag_run_rf_1.json",rf2="runs/saveflag_run_rf_2.json",rf3="runs/saveflag_run_rf_3.json",rf4="runs/saveflag_run_rf_4.json",rf1b="runs/rf/lists/rf_1_b.json",rf2b="runs/rf/lists/rf_2_b.json",rf3b="runs/rf/lists/rf_3_b.json",rf4b="runs/rf/lists/rf_4_b.json",rf1st="runs/rf/lists/rf_1_st.json",rf2st="runs/rf/lists/rf_2_st.json",rf3st="runs/rf/lists/rf_3_st.json",rf4st="runs/rf/lists/rf_4_st.json").items()}
def first(a,b):
    for i,(x,y) in enumerate(zip(a,b)):
        if x!=y: return i
    return min(len(a),len(b))
def last(a,b): # common suffix
    k=0
    while k<min(len(a),len(b)) and a[-1-k]==b[-1-k]: k+=1
    return k
def nd(a,b): return sum(x!=y for x,y in zip(a,b))
for a,b in [("run1","dir1"),("run1","end1"),("run1","run1st"),("dir1","dir1st"),("end1","end1st"),("rf1","rf1b"),("rf2","rf2b"),("rf3","rf3b"),("rf4","rf4b"),("rf1","rf1st"),("rf2","rf2st"),("rf3","rf3st"),("rf4","rf4st"),("rf3","v3"),("rf4","ac2"),("rf3","rf4"),("run1","v3")]:
    A,B=run[a],run[b]; print(a,b,"len",len(A),len(B),"first diff",first(A,B),"common suffix",last(A,B),"n diff",nd(A,B))
for n,p in [("run1","run1st"),("rf3","rf3st"),("rf4","rf4st")]:
    A,B=run[n],run[p]; i=first(A,B); print(n,[f"{x:08x}" for x in A[i-3:i+30]]); print(p,[f"{x:08x}" for x in B[i-3:i+30]])
for n,e in run.items(): print(n,len(e),"last nonzero",max(i for i,v in enumerate(e) if v)+1,"bad",sum(v>>32!=0 for v in e),sum(v>>16&0xC0!=0 for v in e),sum((v>>24&3)==3 or (v>>26&3)==3 for v in e),"stick max",max(abs((v>>8&255^128)-128) for v in e),max(abs((v&255^128)-128) for v in e))
