import subprocess,glob,os,sys
from concurrent.futures import ThreadPoolExecutor as P
R="~/code/oss/root";M="../probes/state-classes/master/math/minuit2";S="../probes/state-classes/"
inc=f"-std=c++20 -I{S}/stub -I{M}/inc -I{R}/math/mathcore/inc -I{R}/core/foundation/inc -I{M}/src".split()
def build(d,flags):
  os.makedirs(f"{S}/{d}",exist_ok=True)
  fs=[f for f in glob.glob(M+"/src/**/*.cxx",recursive=True) if "Minuit2Minimizer" not in f and "TMinuit2" not in f]
  def c(f):
    o=f"{S}/{d}/{os.path.basename(f)}.o"
    if os.path.exists(o): return []
    r=subprocess.run(["c++",*flags,*inc,"-c",f,"-o",o],capture_output=True,text=True); return [l for l in r.stderr.splitlines() if "error" in l][:3]
  with P(8) as p:
    for f,e in zip(fs,p.map(c,fs)):
      if e: print(f,e)
  return glob.glob(f"{S}/{d}/*.o")
def run(n,d,flags):
  objs=build(d,flags)
  r=subprocess.run(["c++",*flags,*inc,f"{S}/{n}.cxx",*objs,"-o",f"{S}/{n}"],capture_output=True,text=True)
  print("\n".join([l for l in r.stderr.splitlines() if "error" in l or '", ref' in l][:15]))
  if r.returncode==0:
    q=subprocess.run([f"{S}/{n}"],capture_output=True,text=True); print(q.returncode); print(q.stdout); print(q.stderr[-1500:])
if __name__=="__main__":
  for n in sys.argv[1:]: run(n,"objm",["-O1","-DNDEBUG"])
