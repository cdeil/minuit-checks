"""Time matched unbinned fits. See benchmarks.md for setup and versions."""

import csv
import platform
from time import perf_counter

import numba as nb
import numpy as np
import ROOT as R
from iminuit import Minuit
from iminuit.cost import UnbinnedNLL
from numba_stats import truncexpon, truncnorm

NAMES = ("fraction", "mean", "width", "slope")
START = (0.45, 0.48, 0.12, -1.2)
LIMITS = ((0.05, 0.95), (0.2, 0.8), (0.04, 0.25), (-4.0, -0.1))
STEPS = (0.02, 0.01, 0.01, 0.1)
REPEATS = 7


def sample(n):
    rng = np.random.default_rng(42)
    signal = rng.normal(0.5, 0.1, n)
    signal = signal[(0 < signal) & (signal < 1)][: n // 2]
    background = -np.log1p(rng.random(n - len(signal)) * np.expm1(-1))
    x = np.concatenate((signal, background))
    rng.shuffle(x)
    return x


@nb.njit
def density(x, fraction, mean, width, slope):
    signal = truncnorm.pdf(x, 0.0, 1.0, mean, width)
    background = truncexpon.pdf(x, 0.0, 1.0, 0.0, -1.0 / slope)
    return fraction * signal + (1 - fraction) * background


@nb.njit(parallel=True, fastmath=True)
def parallel_cost(x, fraction, mean, width, slope):
    signal = truncnorm.pdf(x, 0.0, 1.0, mean, width)
    background = truncexpon.pdf(x, 0.0, 1.0, 0.0, -1.0 / slope)
    return -np.log(fraction * signal + (1 - fraction) * background).sum()


def benchmark(n):
    x = sample(n)
    cost = UnbinnedNLL(x, density)

    def parallel(*args):
        return parallel_cost(x, *args)

    def fit_iminuit(f):
        m = Minuit(f, *START, name=NAMES)
        if f is parallel:
            m.errordef = Minuit.LIKELIHOOD
        m.limits = LIMITS
        m.errors = STEPS
        m.strategy = 1
        m.tol = 0.1
        m.migrad(iterate=1).hesse()
        if not (m.valid and m.accurate):
            raise RuntimeError(m.fmin)
        return np.array(m.values), np.array(m.errors)

    obs = R.RooRealVar("x", "x", 0.0, 1.0)
    data = R.RooDataSet.from_numpy({"x": x}, [obs])
    params = [
        R.RooRealVar(name, name, val, *bounds)
        for name, val, bounds in zip(NAMES, START, LIMITS)
    ]
    frac, mu, sigma, slope = params
    signal = R.RooGaussian("signal", "signal", obs, mu, sigma)
    background = R.RooExponential("bkg", "bkg", obs, slope)
    model = R.RooAddPdf("model", "model", [signal, background], [frac])
    nll = model.createNLL(data, EvalBackend="cpu")

    def reset(values):
        for p, value, step in zip(params, values, STEPS):
            p.setVal(value)
            p.setError(step)

    for values in (START, (0.52, 0.51, 0.11, -0.85)):
        reset(values)
        np.testing.assert_allclose(
            [cost(*values) / 2, parallel(*values)], nll.getVal(), rtol=1e-10
        )

    def fit_roofit():
        reset(START)
        m = R.RooMinimizer(nll)
        m.setPrintLevel(-1)
        m.setStrategy(1)
        m.setEps(0.1)
        if m.minimize("Minuit2", "migrad") or m.hesse():
            raise RuntimeError("RooFit minimization or HESSE failed")
        result = m.save()
        if result.covQual() != 3:
            raise RuntimeError("RooFit covariance inaccurate")
        return np.array([p.getVal() for p in params]), np.array(
            [p.getError() for p in params]
        )

    fits = {
        "RooFit CPU": fit_roofit,
        "UnbinnedNLL": lambda: fit_iminuit(cost),
        "Parallel Numba": lambda: fit_iminuit(parallel),
    }
    reference, errors = fit_roofit()
    times = {key: [] for key in fits}
    diffs = {key: [] for key in fits}
    for i in range(-1, REPEATS):
        keys = list(fits)
        for key in keys[i % len(keys) :] + keys[: i % len(keys)]:
            start = perf_counter()
            values, unc = fits[key]()
            elapsed = (perf_counter() - start) * 1000
            delta = np.max(np.abs(values - reference) / errors)
            relative = np.max(np.abs(unc / errors - 1))
            if not (delta < 0.02 and relative < 0.01):
                raise ValueError(
                    (n, key, delta, relative, values, reference, unc, errors)
                )
            if i >= 0:
                times[key].append(elapsed)
                diffs[key].append([delta, relative])

    for key in fits:
        stats = np.percentile(times[key], [25, 50, 75])
        row = [platform.system(), n, key, REPEATS, *stats, *np.max(diffs[key], axis=0)]
        print(row, flush=True)
        yield row


if __name__ == "__main__":
    R.gROOT.SetBatch(True)
    R.RooMsgService.instance().setGlobalKillBelow(R.RooFit.ERROR)
    print(R.gROOT.GetVersion(), nb.get_num_threads(), flush=True)
    with open("roofit.csv", "w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            [
                "os",
                "events",
                "method",
                "repeats",
                "q25_ms",
                "median_ms",
                "q75_ms",
                "max_delta_sigma",
                "max_rel_error_diff",
            ]
        )
        for size in (1_000, 100_000, 1_000_000):
            writer.writerows(benchmark(size))
            stream.flush()
