import json,glob,collections
from rsp_lib import RUNS
for f in sorted(glob.glob(str(RUNS/'big_surv.jsonl.*'))):
    R=[json.loads(l) for l in open(f)]; b=[r for r in R if r['A'] is not None]
    al=[r for r in b if r['alive']]
    print(f[-8:],len(R),'big',len(b),'ended',sum(r['end'] for r in b),'alive',len(al))
    sx=lambda A: A if A<0x800000 else A-0x1000000
    print('   alive write addresses',sorted(hex(sx(r['A'])) for r in al))
    dead=[sx(r['A']) for r in b if not r['alive']]; print('   dead range',hex(min(dead)),hex(max(dead)))
    print('   faulted game thread',sum(r['faulted']!='00000000' for r in b))
