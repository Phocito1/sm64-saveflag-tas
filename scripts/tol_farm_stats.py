import json,glob,collections
F=0;P=0;T=collections.Counter();H=[];R=[]
for f in glob.glob('runs/tol/farm.1*.jsonl'):
    for l in open(f):
        r=json.loads(l)
        if 'pic' in r: P+=1; T['evals']+=r['tally'][0]; T['break']+=r['tally'][1]; T['inrange']+=r['tally'][2]; T['hit']+=r['tally'][3]; H+=[(f[-9:-6],r['pic'][:6],r['first']['end'],q) for q in r['hits']]
        if 'real' in r: R+=r['real']
        if 'HIT' in r: print('REAL HIT',r['HIT'],r['tag'],r['first'])
        if 'cand' in r: print('cand',r['cand'][:6],r['want'],r['ends'])
        if 'total' in r: print(r['total'])
print('pictures',P,dict(T)); [print(h) for h in H]
i=[(a,l,k) for e,v,w in R for a,l,k in w if 0x25c00<=a<0x38f800]
print('real derails',len(R),'with in-range write',sum(any(0x25c00<=a<0x38f800 for a,_,_ in w) for e,v,w in R),'first task',sum(k==1 for a,l,k in i),'later',sum(k>1 for a,l,k in i)); print(sorted({(hex(a),l,k) for a,l,k in i}))
