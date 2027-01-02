"""Compare the realistic fits. usage: realtab.py A [B]"""
import sys
from collections import Counter, defaultdict
def read(v):
    R=[l.split() for l in open(f'out/real-{v}.txt')]
    return R
names=sys.argv[1:]; D={v:read(v) for v in names}
n={len(r) for r in D.values()}
if len(n)!=1 or 0 in n: sys.exit(f'incomplete result files {n}')
best=defaultdict(lambda:1e300)
for v in names:
    for r in D[v]:
        if r[4]=='1': best[r[0],r[1]]=min(best[r[0],r[1]],float(r[7]))
def kind(r):
    if r[4]!='1': return 'invalid'
    if float(r[8])>0.01: return 'stuck'
    return 'best' if float(r[7])<best[r[0],r[1]]+0.01 else 'other'
for v in names:
    print('==',v,'  family start | per strategy: stuck(valid, falls >0.01 along one parameter) / other(valid, higher) / invalid / best; stuck flagged accurate; calls')
    for fam in ('yields','signal','fraction','curve'):
        for st in '012':
            o=[]
            for s in '012':
                R=[r for r in D[v] if r[0]==fam and r[2]==st and r[3]==s]; C=Counter(map(kind,R))
                o.append(f"{C['stuck']:3d}/{C['other']:3d}/{C['invalid']:3d}/{C['best']:4d} acc{sum(kind(r)=='stuck' and r[5]=='1' for r in R):3d} {sum(int(r[6]) for r in R)/len(R):.0f}")
            print(f'{fam:9s}{st} | '+' | '.join(o))
if len(names)>1:
    a=names[0]
    for b in names[1:]:
        for s in '012':
            T=Counter(kind(x)+'->'+kind(y) for x,y in zip(D[a],D[b],strict=True) if x[3]==s); print(a,b,'strategy',s,dict(T), 'calls %+.2f %%'%(100*(sum(int(y[6]) for y in D[b] if y[3]==s)/sum(int(x[6]) for x in D[a] if x[3]==s)-1)))
        for x,y in zip(D[a],D[b]):
            if kind(x)=='best' and kind(y)!='best': print('LOST',x[:10],'=>',y[4:10])
