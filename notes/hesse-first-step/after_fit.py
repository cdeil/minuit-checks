import subprocess as sp, sys, collections
from pathlib import Path
here=Path(__file__).resolve().parent; T=Path.cwd(); V=sys.argv[1]; os=sys.argv[2:]
M=[("float","1e-7",4),("noise","1e-7",4),("float","1e-10",4),("exact","8.88e-16",4),("exact","8.88e-16",8),("zero","0",4)]
def b(n):
    e=T/f"af-{n}"; r=T/"bin"/n
    sp.run(["c++","-std=c++17","-O2","-DMATHCORE_STANDALONE","-DROOT_Math_VecTypes",f"-I{V}",f"-I{r}/inc",f"-I{T}/base/math/mathcore/inc",f"-I{T}/base/core/foundation/inc",here/"after_fit.cxx",r/"lib/libMinuit2.a",r/"lib/libMinuit2Math.a","-pthread","-o",e],check=True); return e
E=[b(n) for n in os]
S=["MIGRAD 0","MIGRAD 1","MIGRAD 2","SIMPLEX"]
print("mode, constant up to, fit, n, changed | right within 2%: before after gained lost | >10% off but accurate: before after | calls per HESSE before after")
for mode,eps,p in M:
    o=[sp.run([e,eps,"12000",str(p),mode],capture_output=True,text=True,check=True).stdout.split("\n")[:-1] for e in E]
    for s in range(4):
        x=[[l.split() for l in q[s::4]] for q in o]; c=collections.Counter()
        for i,j in zip(*x):
            if i[2]=="invalid" or j[2]=="invalid": c["inv"]+=i!=j; continue
            c["n"]+=1; c["ch"]+=i!=j
            g,h=[a[2]=="1" and float(a[4])<.02 for a in (i,j)]; c["g"]+=g; c["h"]+=h; c["gain"]+=h and not g; c["lost"]+=g and not h
            for t,a in zip("bB",(i,j)): c[t]+=a[2]=="1" and not float(a[4])<.1; c["c"+t]+=int(a[3])
        print(f"{mode:6s}{eps:>9s} 1e{p} {S[s]:9s}{c['n']:6d}{c['ch']:6d} | {c['g']:6d}{c['h']:6d}{c['gain']:6d}{c['lost']:5d} | {c['b']:5d}{c['B']:5d} | {c['cb']/c['n']:.2f} {c['cB']/c['n']:.2f}",flush=True)
