import subprocess,re,sys
V=sys.argv[1].split(','); cases=[(2,3000),(5,1500),(10,500),(30,60),(100,6)]
for mode in ([],['m']):
  for n,rep in cases:
    if mode and n>10: continue
    if mode: rep=max(3,rep//10)
    b={};i={};sums={}
    for k in range(7):
      for v in V:
        r=subprocess.run(['/usr/bin/time','-l','./bench-'+v,str(n),str(rep)]+mode,capture_output=True,text=True)
        t=float(re.search(r'us +([\d.]+)',r.stdout)[1]); ins=int(re.search(r'(\d+) +instructions',r.stderr)[1])
        b[v]=min(b.get(v,1e18),t); i[v]=min(i.get(v,1<<62),ins); sums[v]=r.stdout.split('calls')[1]
    print('minos' if mode else 'migrad',n,'time us',' '.join(f'{v}={b[v]:.2f}({b[v]/b[V[0]]:.3f})' for v in V),'| instr',' '.join(f'{v}={i[v]/i[V[0]]:.3f}' for v in V),'| same results',len(set(sums.values()))==1,flush=True)
