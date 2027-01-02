import sys,collections
a,b=[[l.split() for l in open(p)] for p in sys.argv[1:3]]
T=collections.OrderedDict()
for x,y in zip(a,b):
    t=T.setdefault((x[0],x[1]),[0,0,0,0,0,0]); t[0]+=1; t[1]+= x[:7]==y[:7] and x[8:]==y[8:]
    if len(x)==9 and len(y)==9: t[2]+=int(x[4]); t[3]+=int(y[4]); t[4]+=x[6]=='True'; t[5]+=y[6]=='True'
print('method problem n same nfevA nfevB successA successB')
for k,v in T.items(): print(*k,*v)
