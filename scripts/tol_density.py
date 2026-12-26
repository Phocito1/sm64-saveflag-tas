"""Offline statistics for research/N-01: density of 0x20-byte writes near the save block, per evaluation, plus real farm derails per hour."""
import collections, glob, json, math
P = 34 * 1911
near = collections.Counter(); ev = 0; first = []
for t in range(22):
    seen = 0
    for l in open(f'runs/tol/pics_all{t}.txt'):
        if l[0] not in 'PQ': continue
        q = l.split()
        for w in q[4:5]:
            p = w.split(':')
            if len(p) < 3 or p[1] != '20': continue
            a = int(p[0], 16)
            if 0x200000 <= a < 0x210000: near[t] += 1; first.append(a)
    ev += P
print('evaluations', ev, 'single 0x20 writes in bank 0x20:', len(first), 'within 0x206000-0x209000:', sum(0x206000 <= a < 0x209000 for a in first), 'start in 2076f0..207708:', sum(0x2076F0 <= a <= 0x207708 for a in first))
d = len(first) / ev / 8192
print(f'density per 8-byte start per evaluation {d:.2e}; 4 starts: 2^{math.log2(4 * d):.1f}')
print('low 3 hex digits of a, top', collections.Counter(a & 0xfff for a in first).most_common(12))
tot = collections.Counter()
for f in glob.glob('runs/tol/farm.10*.jsonl'):
    for l in open(f):
        r = json.loads(l)
        if 'pic' in r: tot['pics'] += 1; tot['evals'] += r['tally'][0]; tot['hits'] += len(r['hits'])
        for e, v, w in r.get('real', []):
            tot['derails'] += 1
            for a, l2, k in w:
                if 0x200000 <= a < 0x210000: tot['real bank 0x20'] += 1; print('real write bank 20', hex(a), l2, k)
print(dict(tot))
