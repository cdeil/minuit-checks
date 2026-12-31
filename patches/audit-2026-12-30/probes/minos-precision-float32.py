"""MINOS on non-quadratic cost functions computed in single precision, Minuit.precision = 1e-7.

Three kinds of fits, 100 random data sets each. The reference intervals come from the same fit
in double precision with the default precision (run in the same build).
"""
import warnings

import numpy as np

from iminuit import Minuit


def make(kind, seed, dtype):
    rng = np.random.default_rng(seed)
    if kind == "gauss":
        data = rng.normal(1, 2, size=200).astype(dtype)

        def f(mu, sigma):
            z = (data - dtype(mu)) / dtype(sigma)
            return float(dtype(0.5) * np.sum(z * z, dtype=dtype) + dtype(len(data)) * np.log(dtype(sigma)))

        return f, dict(mu=0.5, sigma=1.5), 0.5, dict(sigma=(0.1, None))
    if kind == "expdecay":
        x = np.linspace(0, 10, 40).astype(dtype)
        y = (5 * np.exp(-x / 2) + 1 + 0.1 * rng.normal(size=40)).astype(dtype)

        def f(amp, tau, c):
            r = (y - (dtype(amp) * np.exp(-x / dtype(tau)) + dtype(c))) / dtype(0.1)
            return float(np.sum(r * r, dtype=dtype))

        return f, dict(amp=4, tau=1.5, c=0.5), 1.0, dict(tau=(0.1, None))
    if kind == "poisson":
        n = rng.poisson(20 + 80 * np.exp(-0.5 * ((np.arange(30) - 15) / 3.0) ** 2)).astype(dtype)
        k = np.arange(30).astype(dtype)

        def f(b, s, mu, sig):
            lam = dtype(b) + dtype(s) * np.exp(dtype(-0.5) * ((k - dtype(mu)) / dtype(sig)) ** 2)
            return float(np.sum(lam - n * np.log(lam), dtype=dtype))

        return f, dict(b=15, s=60, mu=14, sig=4), 0.5, dict(b=(0, None), s=(0, None), sig=(0.5, 10))
    raise ValueError(kind)


def fit(kind, seed, dtype, prec):
    f, start, up, limits = make(kind, seed, dtype)
    m = Minuit(f, **start)
    m.errordef = up
    for k, v in limits.items():
        m.limits[k] = v
    if prec is not None:
        m.precision = prec
    m.migrad()
    if m.valid:
        m.minos()
    return m


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    for kind in ("gauss", "expdecay", "poisson"):
        st = dict(n=0, migrad_valid=0, minos_n=0, minos_valid=0, within_10pct_of_double=0, nfcn=0)
        for seed in range(100):
            ref = fit(kind, seed, np.float64, None)
            m = fit(kind, seed, np.float32, 1e-7)
            st["n"] += 1
            st["migrad_valid"] += m.valid
            st["nfcn"] += m.nfcn
            if not m.valid:
                continue
            for name, me in m.merrors.items():
                st["minos_n"] += 1
                st["minos_valid"] += me.is_valid
                if me.is_valid and ref.valid and name in ref.merrors and ref.merrors[name].is_valid:
                    r = ref.merrors[name]
                    d = max(abs(me.lower / r.lower - 1), abs(me.upper / r.upper - 1))
                    st["within_10pct_of_double"] += d < 0.1
        print(f"{kind:9s} float32, precision 1e-7:", {k: int(v) for k, v in st.items()})
