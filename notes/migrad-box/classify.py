"""Classify the false valid fits. usage: classify.py VARIANT [SET] [CONDS]"""
import sys, math
from collections import Counter
v=sys.argv[1]; st=sys.argv[2] if len(sys.argv)>2 else ''; conds=sys.argv[3] if len(sys.argv)>3 else '012345'
def fits(c,s,g):
    F=None;P=[]
    for l in open(f'out/r-{v}-{c}-{s}-{g}{st}.txt'):
        w=l.split()
        if w[0]=='F':
            if F: yield F,P
            F=w;P=[]
        else: P.append(w)
    yield F,P
T=Counter()
print('cond strat grad: false valid: [limit&g2<0] [limit&g2 unknown] [limit&g2>0] [no stuck limit parameter] | also cov flags | right fits with g2<0 / of those gain>2e-6')
for c in conds:
  for s in '012':
    for g in '01':
      C=Counter(); worst={}
      for F,P in fits(c,s,g):
        if F[2]!='1': continue
        bad=float(F[4])>0.01
        kinds=[];neg=False
        for p in P:
            dl,du,ge,a,g2=float(p[4]),float(p[5]),float(p[7]),float(p[8]),float(p[10])
            r=dl+du;d=min(dl,du);fall=-ge*(1 if dl<du else -1)
            # stuck: near the limit, the function falls inwards and its minimum along this parameter is much further in than now
            stuck = fall>0 and d<0.01*r and fall/a>3*d and fall*fall/2/a>1e-7
            if g2<0: neg=True
            if stuck: kinds.append('neg' if g2<0 else 'unk' if math.isnan(g2) else 'pos')
        if bad:
            k='neg' if 'neg' in kinds else 'unk' if 'unk' in kinds else 'pos' if 'pos' in kinds else 'none'
            C[k]+=1; C['cov'+F[9]]+=1
            if neg and k!='neg': C['neg-elsewhere']+=1
            if k in('none','pos'): worst.setdefault(k,[]).append((F[1],float(F[4])))
        else:
            C['right']+=1; C['rneg']+=neg; C['rstuck']+=bool(kinds)
      T+=C
      print(f"1e{c} {s} {'NA'[int(g)]}: {C['neg']:4d} {C['unk']:4d} {C['pos']:4d} {C['none']:4d} | {[(k,C[k]) for k in sorted(C) if k.startswith('cov')]} negelse {C['neg-elsewhere']} | {C['rneg']} stuck {C['rstuck']} of {C['right']}", {k:w[:4] for k,w in worst.items()})
print(T)
