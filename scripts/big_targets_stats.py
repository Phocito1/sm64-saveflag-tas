import json,collections
from rsp_lib import RUNS
j=json.load(open(RUNS/'rsp_targets_idx1.json'))
print('row,end',[hex(v) for v in j['meta']],len(j['out']))
T=collections.defaultdict(list)
for t,name,nxt,W,Rd,info in j['out']:
    big=[w for w in W if w[3]>=15]
    if big: T[t].append((name,nxt,[hex(v) for v in big[0]],hex(info['w1']),hex(info['seg']),hex(info['pix'])))
for t in sorted(T):
    v=T[t]; print(f'{t:03x} n{len(v)} next-task {sum(q[1] for q in v)}'); 
    for q in v[:3]: print('     ',q)
