"""usage: corpuscmp.py A B : limited corpus. right: valid and within 0.05 of the best value that any strategy and build found"""
import sys
from collections import Counter,defaultdict
a,b=sys.argv[1:3]; tot=Counter(); N=None
for m in ("float-1e-7-4","noise-1e-7-4","float-1e-10-4","exact-8.88e-16-8","exact-8.88e-16-10","exact-8.88e-16-12"):
    D={(v,s):[l.split() for l in open(f'out/c-{v}-{m}-{s}.txt')] for v in (a,b) for s in '012'}
    n={len(x) for x in D.values()}; assert len(n)==1 and n!={0},n
    best=[min(float(D[k][i][5]) for k in D) for i in range(n.pop())]
    T=Counter(); lost=[]; calls=[0,0]
    for s in '012':
        for i,(x,y) in enumerate(zip(D[a,s],D[b,s])):
            k=lambda w:'invalid' if w[2]!='1' else 'right' if float(w[5])<=best[i]+.05 else 'high'
            T['changed']+=x[2:]!=y[2:]; T[k(x)+'->'+k(y)]+=1; calls[0]+=int(x[3]); calls[1]+=int(y[3]); T['badcount']+=y[3]!=y[4]
            if k(x)=='right'!=k(y): lost.append((s,i,x[1],'%.3g'%(float(x[5])-best[i]),k(y),'%.3g'%(float(y[5])-best[i])))
    print(m,dict(T),'calls %+.2f %%'%(100*(calls[1]/calls[0]-1)),'lost:',lost[:6]); tot+=T
print('all',dict(tot))
