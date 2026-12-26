"""S-11: which list ends and RSP states does the short setup (S-05 head) reach in ii8? SEARCH ONLY (states; in ii they continue like power-on, S-09).
    python scripts/ss8_calib.py <seconds> <seed> <sounds per variant>   -> runs/ss/j8.<seed>.jsonl, states runs/ss/jstates/"""
import ss_ii8, time, random, sys, json, pickle, zlib, collections
import n64
t0=time.time(); secs, seed, cnt = float(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
import sh_lib as H
from sh_lib import L, D
from pair_late import patterns, press
import ss_scan as SS
O=SS.O; (O/"jstates").mkdir(exist_ok=True)
def world():
    """World("none") with the slow start from power-on kept in a file"""
    import pair_gen as G
    return H.World("none")
if __name__ == "__main__":
    w=world(); print("world",round(time.time()-t0,1),flush=True); t0=time.time()
    E=SS.evaluator(); r=random.Random(seed); n=collections.Counter(); out=open(O/f"j8.{seed}.jsonl","a")
    rows=[json.loads(l) for k in range(1,6) for l in open(D/f"calib.{k}.jsonl")]
    while time.time()-t0<secs:
        q=r.choice(rows); ln=len(q["tail"]); st=w.tail_state(q["tail"],ln-17); S=[]; n["variants"]+=1
        for p in [[]]+r.sample(patterns(ln-16,ln-7),cnt):
            b=w.sound(st,press(q["tail"],p)); n["sounds"]+=1
            if not b: n["no derail"]+=1; continue
            if not b[0]: n["other read"]+=1; continue
            i,k=E.add(b[1])
            if i<0: continue
            f=O/"jstates"/f"{k}.z"
            if not f.exists(): f.write_bytes(E.dump(i)); n["new states"]+=1
            E.d.fe_drop(i); S.append([b[0],k,w.plain.vi])
        out.write(json.dumps(dict(pic=q["pic"],v=q["plan"]["v"],s=S))+"\n"); out.flush()
        print(round(time.time()-t0),dict(n),[(hex(a),k[:4],v) for a,k,v in S[:4]],flush=True)
