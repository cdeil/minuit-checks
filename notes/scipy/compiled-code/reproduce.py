"""One minimal script per finding, each in its own process.

    python reproduce.py            all of them
    python reproduce.py <name>     one
"""
import subprocess
import sys

CASES = {}
CASES["slsqp-workspace"] = """
n, meq = 10, 100
A = np.random.default_rng(0).normal(size=(meq, n))
for _ in range(20):
    r = minimize(lambda x: x @ x, np.ones(n), method="SLSQP", constraints=dict(type="eq", fun=lambda x: A @ x - 1))
print(r.status, r.message)
"""
CASES["trust-krylov-flat"] = """
# Huber loss: the Hessian is zero until the distance is below 1
f = lambda x: np.where(abs(x - 20) < 1, 0.5 * (x - 20)**2, abs(x - 20) - 0.5).sum()
for m in ("trust-krylov", "trust-ncg"):
    r = minimize(f, [0.0, 0.0], jac=lambda x: np.clip(x - 20, -1, 1), hess=lambda x: np.diag(1.0 * (abs(x - 20) < 1)), method=m)
    print(m, r.x, r.success, r.message)
from scipy.optimize._trlib import TRLIBQuadraticSubproblem as Q
for junk in (7.0, -3e5):
    a = [np.full(s, junk) for s in range(1, 400) for _ in range(8)]; del a
    print("step for g = (1, 0), H = 0, radius 1:", Q(np.zeros(2), None, lambda x: np.array([1.0, 0]), lambda x: np.zeros((2, 2)), None).solve(1.0)[0])
"""
CASES["trust-krylov-hotstart"] = """
from scipy.optimize._trlib import TRLIBQuadraticSubproblem as Q
r = np.random.default_rng(1); n = 32
U = np.linalg.qr(r.normal(size=(n, n)))[0]; H = (U * 10.0**np.linspace(-9, 3, n)) @ U.T; g = H @ r.normal(size=n)
q = Q(np.zeros(n), None, lambda x: g, lambda x: H, None, tol_rel_i=1e-8, tol_rel_b=1e-6)
q.Q[:] = 1e3   # stands for whatever np.empty returns
s, _ = q.solve(100.0); radius = np.linalg.norm(s) / 2; s, _ = q.solve(radius)
print("length of the step / trust radius:", np.linalg.norm(s) / radius)
"""
CASES["minpack-kept-x"] = """
t = np.linspace(0, 1, 50); y = 3 * np.exp(-2 * t)
kept, copies = [], []
def res(p): kept.append(p); copies.append(p.copy()); return p[0] * np.exp(-p[1] * t) - y
leastsq(res, [1.0, 1.0]); a = [np.full(s, 7.0) for s in range(40, 80) for _ in range(99)]
print("kept  ", [x.tolist() for x in kept[3:7]]); print("copies", [x.tolist() for x in copies[3:7]])
"""
CASES["minpack-buffer"] = """
t = np.linspace(0, 1, 50); y = 3 * np.exp(-2 * t); buf = np.zeros(50)
def res(p): np.subtract(p[0] * np.exp(-p[1] * t), y, out=buf); return buf
print("true (3, 2), found", *leastsq(res, [1.0, 1.0]), "(1 to 4 means success)")
"""
CASES["minpack-short-diag"] = """
print([leastsq(lambda x: x - 1, np.zeros(3), diag=[1.0], full_output=True)[-1] for _ in range(5)])
"""
CASES["tnc-strided-scale"] = """
t = np.array([1.0, 20, 300]); table = np.full((3, 2), 1e-7); table[:, 0] = t
for scale in (t, table[:, 0]):
    r = minimize(lambda x: ((x / t - 1)**2).sum(), np.zeros(3), jac=lambda x: 2 * (x / t - 1) / t, method="TNC", options=dict(scale=scale, offset=np.zeros(3)))
    print(r.x, r.success)
"""
CASES["tnc-nan-hang"] = """
minimize(lambda x: ((x + 3)**2).sum(), [1.0, np.nan], jac=lambda x: 2 * (x + 3), bounds=[(None, 1), (None, None)], method="TNC"); print("returned")
"""
CASES["direct-crash"] = """
n = 2100
print(direct(lambda x: x @ x, [(-1, 1)] * n, locally_biased=False, vol_tol=0, maxfun=10000).message)
"""
CASES["direct-memory"] = """
# It takes 20 GB. The limit is there so that the machine does not run out of memory. Linux only.
import resource
resource.setrlimit(resource.RLIMIT_AS, (4_000_000_000,) * 2)
try: direct(lambda x: x @ x, [(-1, 1)] * 2, maxfun=100, maxiter=10**9); print("peak memory", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, "GB")
except MemoryError: print("MemoryError with 4 GB allowed, for 100 function calls in 2 dimensions")
"""
CASES["direct-volume"] = """
r = direct(lambda x: x @ x, [(-1, 1)] * 300, vol_tol=0, eps=0.0, maxfun=20000); print(r.success, r.message)
"""
CASES["lsap-memory"] = """
import resource
c = np.ones((6000, 2000)); linear_sum_assignment(np.eye(3)); now = int(open("/proc/self/statm").read().split()[0]) * 4096
resource.setrlimit(resource.RLIMIT_AS, (now + 50_000_000,) * 2)
try: linear_sum_assignment(c, maximize=True)
except MemoryError: print("MemoryError")
"""
CASES["zeros-complex"] = """
def f(x): print(x, end=" "); np.isnan(x); return x if abs(x) >= 1 else complex(x, 1)
try: brentq(f, -1.0, 4.0)
except Exception as e: print(type(e).__name__, e)
"""
CASES["known-short-gradient"] = """
r = np.random.default_rng(0); n = 200
for i in range(3000):
    A = r.normal(size=(n, n))
    minimize(lambda x: float(((A @ x - 1)**2).sum()), np.zeros(n), method="L-BFGS-B", jac=lambda x: (-2 * A.T @ (A @ x - 1))[:20].copy(), options=dict(maxls=3))
print("end")
"""
CASES["known-strided-gradient"] = """
t = np.array([1.0, 2, 3])
r = minimize(lambda x: ((x - t)**2).sum(), np.zeros(3), jac=lambda x: (2 * (x - t)[::-1])[::-1], method="SLSQP"); print(r.x, r.success)
"""

HEAD = "import numpy as np, scipy, warnings\nfrom scipy.optimize import *\nwarnings.simplefilter('ignore')\n"
if __name__ == "__main__":
    import scipy
    print("scipy", scipy.__version__)
    for name in sys.argv[1:] or CASES:
        try:
            p = subprocess.run([sys.executable, "-c", HEAD + CASES[name]], capture_output=True, text=True, timeout=40)
            end = "" if p.returncode == 0 else f"-> exit code {p.returncode}: " + ((p.stderr.strip().splitlines() or [""])[0][:110])
            print(f"== {name}\n{p.stdout.rstrip()} {end}", flush=True)
        except subprocess.TimeoutExpired:
            print(f"== {name}\n-> no return within 40 s", flush=True)
