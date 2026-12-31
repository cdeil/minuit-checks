"""Recheck the pytest-benchmark inputs without a timer."""

import argparse
import csv
import importlib.util
import sys
from pathlib import Path

import numpy as np


def load_benchmarks(source):
    spec = importlib.util.spec_from_file_location(
        "benchmark_cost", source / "bench/test_cost.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SingleEvaluation:
    """Run the benchmarked callable once and retain the result."""

    def __call__(self, func, *args):
        self.result = func(*args)
        return self.result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iminuit_source", type=Path)
    args = parser.parse_args()
    bench = load_benchmarks(args.iminuit_source)
    capture = SingleEvaluation()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        (
            "events",
            "method",
            "function_calls",
            "minus_two_log_likelihood",
            "max_delta_sigma",
            "max_rel_error_diff",
            "accurate_covariance",
        )
    )
    for n in (10, 1_000, 100_000, 1_000_000):
        bench.test_minuit_UnbinnedNLL(capture, n, False)
        reference = capture.result
        values = np.array(reference.values)
        errors = np.array(reference.errors)
        fval = reference.fval / reference.errordef
        checks = (
            ("Numba", bench.test_minuit, (n, False, True)),
            ("Numba cfunc", bench.test_minuit_cfunc, (n,)),
            ("Parallel Numba", bench.test_minuit_parallel_fastmath, (n, False)),
        )
        writer.writerow(
            (n, "UnbinnedNLL", reference.nfcn, fval, 0, 0, reference.accurate)
        )
        for label, run, params in checks:
            run(capture, *params)
            fit = capture.result
            f = fit.fval / fit.errordef
            delta = np.max(np.abs(np.array(fit.values) - values) / errors)
            rel_error = np.max(np.abs(np.array(fit.errors) / errors - 1))
            if not np.all(np.isfinite([f, delta, rel_error])):
                raise ValueError(f"{n} events, {label}: non-finite result")
            writer.writerow((n, label, fit.nfcn, f, delta, rel_error, fit.accurate))
    for n in (10, 1_000_000):
        bench.test_nll(capture, n, "numba_stats")
        nll = capture.result
        bench.test_nll(capture, n, "scipy.stats")
        np.testing.assert_allclose(capture.result, nll, rtol=1e-13)


if __name__ == "__main__":
    main()
