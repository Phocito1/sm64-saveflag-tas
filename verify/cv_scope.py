import sys,struct; sys.path.insert(0,'scripts'); sys.argv=['x']; import cm_decode as D, pathlib
for p,o in ((7,0),(9,1),(14,1)):
 b=pathlib.Path('runs/cv_review/scope_cv_419_%x.bin'%p).read_bytes(); w=struct.unpack('>%dI'%(len(b)//4),b); print(p, D.CONS.get(p)); print('\n'.join(D.afd(w,o)))
