"""Compare the ASY template cost and its derivatives with a 120-digit reference.

Prints one row per region: worst error divided by max(1, |reference|) of value,
d/dmu and d/dvar. Errors in the value matter in absolute terms, so the largest
absolute value error is printed as well.
"""

import mpmath as mp
import numpy as np

from iminuit.cost import _template_nll_asy_grad, template_nll_asy

mp.mp.dps = 120


def reference(n, mu, var):
    a, b = 1 + mu**2 / var, mu / var
    value = (
        mp.loggamma(n + 1) + mp.loggamma(a) - mp.loggamma(a + n)
        + a * mp.log1p(1 / b) + n * mp.log1p(b)
    )
    da = mp.digamma(a) - mp.digamma(a + n) + mp.log1p(1 / b)
    db = -a / (b * (1 + b)) + n / (1 + b)
    return value, da * 2 * mu / var + db / var, -da * mu**2 / var**2 - db * mu / var**2


REGIONS = {
    # name: (log10 mu, log10 of the effective template entries mu**2/var, kind of n)
    "typical: 1-1e4 counts, 1-1e6 template entries": ((0, 4), (0, 6), "poisson"),
    "large template: 1e6-1e12 entries": ((0, 6), (6, 12), "poisson"),
    "Poisson limit: 1e12-1e40 entries": ((0, 6), (12, 40), "poisson"),
    "large counts 1e6-1e12": ((6, 12), (0, 40), "poisson"),
    "tiny expectation 1e-5-1": ((-5, 0), (-5, 12), "poisson"),
    "empty bins": ((-5, 8), (-5, 30), "zero"),
    "far from expectation": ((-3, 8), (-3, 30), "far"),
    "weighted, non-integer counts": ((-1, 6), (-1, 20), "real"),
    "switch at 32": ((1.2, 1.8), (1.2, 1.8), "real"),
}


def main():
    rng = np.random.default_rng(20270101)
    print("region | value abs | value rel | dmu | dvar | nonfinite")
    for name, (lm, lk, kind) in REGIONS.items():
        worst, bad = np.zeros(4), 0
        for _ in range(300):
            mu = float(10 ** rng.uniform(*lm))
            var = float(mu**2 / 10 ** rng.uniform(*lk))
            match kind:
                case "poisson":
                    n = float(rng.poisson(mu))
                case "zero":
                    n = 0.0
                case "far":
                    n = float(mu * 10 ** rng.uniform(-4, 4))
                case _:
                    n = float(abs(mu * (1 + rng.normal() * 0.3)))
            v, dm, dv = reference(*map(mp.mpf, (n, mu, var)))
            with np.errstate(all="ignore"):
                x = template_nll_asy([n], [mu], [var])
                gm, gv = _template_nll_asy_grad(*np.array([[n], [mu], [var]]))
            got = [x, x, gm[0], gv[0]]
            ref = [v, v, dm, dv]
            scale = [1] + [max(1, abs(r)) for r in ref[1:]]
            if not np.all(np.isfinite(got)):
                bad += 1
                continue
            err = [float(abs(mp.mpf(float(g)) - r) / s)
                   for g, r, s in zip(got, ref, scale, strict=True)]
            worst = np.maximum(worst, err)
        print(name, *(f"{w:.1e}" for w in worst), bad, sep=" | ")


if __name__ == "__main__":
    main()
