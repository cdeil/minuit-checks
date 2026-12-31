"""Error, square root of the covariance and MINOS for a parabola with exact error 1 near a limit."""

from iminuit import Minuit

print("F=(x-mu)^2, sigma 1. error | sqrt(cov) | MINOS lower/upper (L: at limit)")
for lim in ((0, None), (0, 4), (0, 2), (0, 20)):
    for mu in (0.05, 0.2, 0.5, 1, 2, 3):
        if lim[1] and mu >= lim[1]:
            continue
        m = Minuit(lambda x: (x - mu) ** 2, x=1)
        m.limits = [lim]
        m.migrad()
        m.hesse()
        e = m.errors[0]
        c = m.covariance[0, 0] ** 0.5
        m.minos()
        q = m.merrors[0]
        print(
            lim,
            mu,
            f"x={m.values[0]:.3f} {e:.3f} {c:.3f} {q.lower:.2f}{'L' if q.at_lower_limit else ''} {q.upper:.2f}{'L' if q.at_upper_limit else ''}",
            m.valid,
        )
