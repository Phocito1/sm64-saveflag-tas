import json,collections
from rsp_lib import RUNS, symbolize
R=[json.loads(l) for l in open(RUNS/'big_sweep.jsonl')]
print(len(R))
for kind in ('natural','zero'):
    r=[x for x in R if x['kind']==kind]
    b=[x for x in r if x['A'] is not None]
    print(kind,len(r),'big',len(b),'timer still running at end',sum(x['frozen']<12 for x in b),'ran hist',sorted(collections.Counter(x['ran'] for x in b).items())[:12],'...')
    C=collections.Counter()
    for x in b:
        g=x['thr']['game']; f=x['thr']['faulted']
        C[('faulted' if f!='00000000' else 'nofault'), g[0], g[3]]+=1
    for k,v in C.most_common(12): print('   ',k,v)
    print('   pc from picture',sum(x['pc_from_picture'] for x in b))
    al=[x for x in b if x['frozen']<12]
    for x in al[:200]:
        A=x['A'] if x['A']<0x800000 else x['A']-0x1000000
        print('   alive A',hex(A&0xffffffff) if A>=0 else '-'+hex(-A),'last row',hex(A+0x1fd808),'lvl',x['lvl'],x['act'],'op',x['op'],x['dt'],'cred',x['cred'],'mode',x['mode'],'ran',x['ran'],x['cmd'])
    print('   levels/ops', collections.Counter((x['lvl'],x['op'],x['mode']) for x in b).most_common(12))
