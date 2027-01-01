"""Example 1 of the report: wave equation, a linear system solved in each time step with root(hybr / lm).
As in the report, the Lagrange multipliers start at zero in each step."""
import numpy as np, scipy
import scipy.optimize as op
print("scipy", scipy.__version__)
def matrices(Ns, ds, dt):
    p = -np.array([0.5] + [1.]*(Ns-1) + [0.5])
    c = ds/dt
    A1 = np.zeros((2, Ns+1)); A1[0, 0] = A1[1, -1] = 1
    A = np.block([[c*np.diag(p), A1.T], [A1, np.zeros((2, 2))]])
    B = ((1-c**2)*np.diag(p) + np.diag([0.5]*Ns, 1) + np.diag([0.5]*Ns, -1))/c
    return A, B
def run(Ns, solver, carry=False, Nt=10, ds=0.1, dt=0.1):
    A, B = matrices(Ns, ds, dt)
    u = np.hstack([0, np.sin(np.pi*np.arange(1, Ns)/Ns), 0]); v = np.zeros(Ns-1); mu = np.zeros(2)
    amp, ok = [], []
    for _ in range(Nt):
        rhs = np.hstack([B@u + np.hstack([0., ds*v, 0.]), [0, 0]])
        y, good = solver(lambda y: A@y + rhs, A, np.hstack([u, mu if carry else 0*mu]), rhs)
        unew, mu = y[:Ns+1], y[Ns+1:]
        v = (A[1:Ns, :-2]@u + B[1:Ns, :]@unew)/ds
        u = unew
        amp.append(np.abs(u).max()); ok.append(bool(good))
    return np.array(amp), ok
def direct(f, A, y0, rhs):
    return np.linalg.solve(A, -rhs), True
def root(method, jac):
    def s(f, A, y0, rhs):
        r = op.root(f, y0, jac=(lambda y: A) if jac else None, method=method)
        return r.x, r.success
    return s
for Ns in (6, 7):
    print("Ns", Ns, "direct solve    ", run(Ns, direct)[0].round(3))
    for m in ("hybr", "lm"):
        for jac in (False, True):
            a, ok = run(Ns, root(m, jac))
            print("   ", m, "jac" if jac else "no jac", a.round(3), "all success:", all(ok))
# Cause: fourth step, start values of size 1e-17 instead of 0 give a tiny first trust region (factor*|x0|).
A, B = matrices(6, 0.1, 0.1)
u = np.hstack([0, np.sin(np.pi*np.arange(1, 6)/6), 0]); v = np.zeros(5)
for _ in range(3):
    rhs = np.hstack([B@u + np.hstack([0., 0.1*v, 0.]), [0, 0]])
    un = np.linalg.solve(A, -rhs)[:7]; v = (A[1:6, :-2]@u + B[1:6, :]@un)/0.1; u = un
rhs = np.hstack([B@u + np.hstack([0., 0.1*v, 0.]), [0, 0]])
print("start of step 4: max|u| =", np.abs(u).max())
for name, y0 in (("as is", np.hstack([u, 0, 0])), ("rounded to 0", np.zeros(9)), ("1e-10", np.full(9, 1e-10))):
    for m in ("hybr", "lm"):
        r = op.root(lambda y: A@y + rhs, y0, jac=lambda y: A, method=m)
        print("   start", name, m, "success", r.success, "status", r.status, "max|f|", np.abs(r.fun).max())
