"""Compare the ASY value and both derivatives with 95-digit mpmath arithmetic."""

import mpmath as mp
import numpy as np
from iminuit.cost import _template_nll_asy_grad, template_nll_asy

mp.mp.dps = 95


def expected(n, mu, var):
    a = mu**2 / var + 1
    t = var / mu
    return (
        mp.loggamma(n + 1)
        + mp.loggamma(a)
        - mp.loggamma(n + a)
        + a * mp.log1p(t)
        + n * mp.log1p(1 / t)
    )


rng = np.random.default_rng(20261230)
errors = []
for index in range(1000):
    mu = 10 ** rng.uniform(-3, 6)
    var = mu**2 * 10 ** rng.uniform(-28, 2)
    if index % 5 == 0:
        n = 0.0
    elif index % 5 == 1:
        n = float(rng.poisson(mu))
    elif index % 5 == 2:
        n = mu * rng.uniform(0.01, 100)
    elif index % 5 == 3:
        n = mu * (1 + rng.uniform(-1e-8, 1e-8))
    else:
        n = -rng.uniform(0.0, 0.95)
    nmp, mump, varmp = (mp.mpf(float(x)) for x in (n, mu, var))
    exp = np.array(
        [
            expected(nmp, mump, varmp),
            mp.diff(lambda x, n=nmp, v=varmp: expected(n, x, v), mump),
            mp.diff(lambda x, n=nmp, m=mump: expected(n, m, x), varmp),
        ],
        dtype=float,
    )
    a = np.array([n])
    b = np.array([mu])
    c = np.array([var])
    dmu, dvar = _template_nll_asy_grad(a, b, c)
    got = np.array([template_nll_asy(n, mu, var), dmu[0], dvar[0]])
    err = np.where(np.isfinite(got), np.abs(got - exp) / (1 + np.abs(exp)), np.inf)
    errors.append((tuple(err), (n, mu, var), got, exp))
for i, name in enumerate(("value", "dmu", "dvar")):
    nearby = sorted(errors, key=lambda e: e[0][i], reverse=True)
    print(name, "failing 1e-8", sum(e[0][i] > 1e-8 for e in errors), "worst", nearby[0])
