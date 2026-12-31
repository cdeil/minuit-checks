# Python with iminuit

Use the caller's environment. With iminuit 2.34 these two examples can run independently.

## Weighted least squares

```python
import numpy as np
from iminuit import Minuit
from iminuit.cost import LeastSquares

x = np.arange(5.0)
y = np.array([0.9, 3.2, 4.8, 7.1, 9.0])
sigma = np.full_like(x, 0.2)


def model(x, intercept, slope):
    return intercept + slope * x


cost = LeastSquares(x, y, sigma, model)
m = Minuit(cost, intercept=0.0, slope=1.0)
m.errors[:] = (0.2, 0.1)
m.migrad()
assert m.valid, m.fmin
if not m.accurate:
    m.hesse()
assert m.valid and m.accurate, m.fmin
design = np.column_stack((np.ones_like(x), x)) / sigma[:, None]
solution = np.linalg.lstsq(design, y / sigma, rcond=None)[0]
np.testing.assert_allclose(list(m.values), solution, atol=1e-5)
np.testing.assert_allclose(m.covariance, np.linalg.inv(design.T @ design), rtol=1e-4)
print(m.fmin, m.params, m.nfcn, m.ngrad)
```

The cost object sets the error definition. The least-squares convention above uses known independent standard deviations. If there is a covariance matrix for the observations, whiten the residuals with a factorization of that matrix. A common multiplicative normalization uncertainty is correlated.

## A custom negative log likelihood

```python
import numpy as np
from iminuit import Minuit

sample = np.array([-0.5, 0.25, 0.75, 1.25, 2.5])

checks = 0


def nll(mu, sigma):
    global checks
    checks += 1
    z = (sample - mu) / sigma
    return 0.5 * (z @ z) + len(z) * np.log(sigma)


m = Minuit(nll, mu=0.0, sigma=1.0)
m.errordef = Minuit.LIKELIHOOD
m.limits["sigma"] = (1e-5, None)
m.errors[:] = (0.1, 0.1)
m.tol = 0.001
m.migrad()
assert m.valid, m.fmin
np.testing.assert_allclose(list(m.values), [sample.mean(), sample.std()], atol=0.002)
m.minos("mu")
e = m.merrors["mu"]
assert e.lower_valid and e.upper_valid, e
for delta in (e.lower, e.upper):
    mu = m.values["mu"] + delta
    sigma = np.sqrt(np.mean((sample - mu) ** 2))
    np.testing.assert_allclose(nll(mu, sigma) - m.fval, 0.5, atol=0.006)
print(m.fmin, e, m.nfcn, m.ngrad, "including checks", checks)
```

Here the normalization depends on sigma, so its logarithm must stay in the objective. For built-in costs choose the model signature explicitly.

| Cost | What the model returns |
|---|---|
| `UnbinnedNLL` | Normalized density for each event, or log density with `log=True` |
| `ExtendedUnbinnedNLL` | Expected yield in the fitted range and density scaled by yield, or its logarithm with `log=True`. The first return remains a yield. |
| `BinnedNLL` | By default a cumulative distribution at bin edges for a shape fit |
| `ExtendedBinnedNLL` | By default integrated expected counts up to each edge |
| `NormalConstraint` | A separate cost for external Gaussian information, added by shared parameter name |

Check the cost's interface for weighted histograms, masks, derivatives and multidimensional binning. Inspect the combined parameter names before fitting. With a custom `grad`, provide derivatives of the scalar cost in external parameter order. A built-in cost can instead take the derivative of its model with the shapes that cost specifies.

Use `m.fmin` for current status. Inspect `is_above_max_edm`, `has_reached_call_limit`, `has_parameters_at_limit`, `has_covariance`, `has_made_posdef_covar` and `has_accurate_covar`. Save `tuple(m.values)` and `tuple(m.errors)` before another fit since the views are live. Build independent objects from the saved inputs for comparisons. For a new function precision use `m.precision` when you have measured or justified it. Keep convergence tolerance and floating-point precision separate.
