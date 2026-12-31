# Numerical precision and limits

## A large offset can change a fit

Test the absolute spacing of the objective near the fit. Compare the cost at the solution and after a small known displacement. Repeat in higher precision if possible. Check the actual arithmetic in the model and the reduction. Casting the final scalar to double leaves any rounding that happened earlier in place. Declare the effective precision honestly. A loose EDM target cannot recover information that the model discarded.

For independent Poisson counts the negative log likelihood above the saturated model is a sum of per-bin contributions. For observed `n > 0` and predicted `mu > 0`, set `u = (mu - n) / n` and evaluate `n * (u - log1p(u))`. For `n = 0` the contribution is `mu`. When `u` is very small, a series starting with `u²/2 - u³/3` avoids cancellation. When `mu` is tiny compared with `n`, use `log(mu) - log(n)` for the log ratio so that `u` rounding to −1 cannot erase it. A zero mean with positive counts has infinite cost. Keep the model's domain and zero-count bins.

This example deliberately has a known optimum. It checks the definition of one error and the actual cost increase at both MINOS endpoints. The cost is **half** the usual Poisson deviance.

```python
from math import fsum, inf, log, log1p, sqrt
from iminuit import Minuit

counts = (0, 10020, 19980)
exposure = (0.001, 1, 2)

def term(n, mu):
    if mu < 0 or (mu == 0 and n > 0):
        return inf
    if n == 0:
        return mu
    u = (mu - n) / n
    if abs(u) < 1e-4:
        return n * u**2 * (0.5 + u * (-1 / 3 + u / 4))
    return n * (u - (log(mu) - log(n) if u < -0.5 else log1p(u)))

def nll(rate):
    return fsum(term(n, rate * t) for n, t in zip(counts, exposure))

m = Minuit(nll, rate=9000)
m.errordef = Minuit.LIKELIHOOD
m.limits["rate"] = (0, None)
m.migrad()
assert m.valid
m.minos("rate")
err = m.merrors["rate"]
assert err.lower_valid and err.upper_valid
estimate = sum(counts) / sum(exposure)
sigma = sqrt(sum(counts)) / sum(exposure)
assert abs(m.values["rate"] - estimate) < 0.02 * sigma
for side in (err.lower, err.upper):
    endpoint = m.values["rate"] + side
    # Sum the model analytically before comparing the two endpoints.
    delta = (endpoint - estimate) * sum(exposure) - sum(counts) * log(endpoint / estimate)
    assert abs(delta - 0.5) < 0.005
print(m.nfcn, m.ngrad)
```

An equivalent change must remove only a parameter-independent quantity. Check objective differences at several parameter vectors. Centering at a poor starting value can enlarge an already well-scaled residual sum. Do not mix values from differently offset fits when ranking solutions. Re-evaluate the candidates with one common cost. A better-resolved local profile can still follow the wrong nuisance minimum.

## Check the physical domain

At a limit, verify the actual values seen by the model as well as the final point. Check them against the user's bounds in external units. A rounding step beyond a limit can be enough to invalidate a square root or a log. Capture the coordinate, limits and package versions. Test the objective a small distance inside the domain. Avoid silently clipping an out-of-domain coordinate in the scorer or changing the feasible set to make the fit pass.

For a surprisingly small error, compare the cost rise at one reported standard error with the requested increment. Use an analytic curvature or refit the nuisance parameters for this check. A fixed-parameter slice can be much steeper than a profile. With an active limit, a non-quadratic profile or weak identification, prefer a direct profile check and state the ambiguity.
