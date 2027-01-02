"""Pair the fits of two builds. usage: compare.py A B [SET] [CONDS]"""
import sys
from collections import Counter
a,b=sys.argv[1:3]; st=sys.argv[3] if len(sys.argv)>3 else ''; conds=sys.argv[4] if len(sys.argv)>4 else '012345'
def read(v,c,s,g):
    rows=[l.split() for l in open(f'out/r-{v}-{c}-{s}-{g}{st}.txt') if l[0]=='F']
    if not rows or any(len(w)!=11 for w in rows): sys.exit(f'damaged result file {v} {c} {s} {g}{st}')
    return rows
def k(w): return 'invalid' if w[2]!='1' else 'right' if float(w[4])<=0.01 else 'false'
T=Counter(); calls=[0,0]; n=0
for c in conds:
  for s in '012':
    for g in '01':
      for x,y in zip(read(a,c,s,g),read(b,c,s,g),strict=True):
        if x[1]!=y[1]: sys.exit('different problems')
        n+=1; i,j=k(x),k(y)
        T[i+'->'+j]+=1; calls[0]+=int(x[7]);calls[1]+=int(y[7]); T['changed']+=x[4:7]!=y[4:7]; T['morecalls']+=x[7]!=y[7]
        T['result kept, more calls']+=x[4:7]==y[4:7] and x[7]!=y[7]
        if i=='right' and j!='right' or i!='false' and j=='false': print('LOST',c,s,g,'seed',x[1],i,x[4],x[7],'->',j,y[4],y[7])
print(n,dict(T),'calls',calls, '%+.3f %%'%(100*(calls[1]/calls[0]-1)))
