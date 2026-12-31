"""Check the large-count fit with analytic curvature and a decimal reference."""

import csv
import sys
import warnings
from decimal import Decimal, localcontext

import numpy as np
from iminuit import Minuit, cost
from iminuit.warnings import IMinuitWarning

HEADER = (
    "count",
    "mode",
    "probe",
    "estimate",
    "sigma",
    "migrad_valid",
    "hesse_valid",
    "accurate",
    "migrad_fcn",
    "migrad_grad",
    "hesse_fcn",
    "hesse_grad",
)


def fits(n):
    s = n**0.5

    def cumulative_count(x, q):
        return (n + s * q) * x

    def model_grad(x, q):
        return (s * x)[None, :]

    def series(q):
        r = q / s
        return q**2 * (1 - 2 * r / 3 + r**2 / 2 - 2 * r**3 / 5 + r**4 / 3)

    def series_grad(q):
        return [2 * q / (1 + q / s)]

    official = cost.ExtendedBinnedNLL(
        [n], [0.0, 1.0], cumulative_count, grad=model_grad
    )
    for mode, f, g in (
        ("cost", official, official.grad),
        ("series", series, series_grad),
    ):
        m = Minuit(f, 3.2, grad=g)
        m.errors = [0.2]
        m.strategy = 1
        m.tol = 0.001
        m.migrad(iterate=1, use_simplex=False, ncall=4000)
        valid_migrad = m.valid
        fcn_migrad, grad_migrad = m.nfcn, m.ngrad
        with warnings.catch_warnings():
            warnings.filterwarnings(
                "ignore", "^Hesse invalidated the previous minimum", IMinuitWarning
            )
            m.hesse()
        yield dict(
            zip(
                HEADER,
                (
                    int(n),
                    mode,
                    f(1.0),
                    m.values[0],
                    m.errors[0],
                    valid_migrad,
                    m.valid,
                    m.accurate,
                    fcn_migrad,
                    grad_migrad,
                    m.nfcn - fcn_migrad,
                    m.ngrad - grad_migrad,
                ),
            )
        )


def parse(stream):
    for row in csv.DictReader(stream, delimiter="\t", fieldnames=HEADER):
        row["count"] = int(row["count"])
        for key in ("probe", "estimate", "sigma"):
            row[key] = float(row[key])
        for key in ("migrad_valid", "hesse_valid", "accurate"):
            row[key] = row[key] == "true"
        yield row


def verify(engine, row):
    with localcontext() as ctx:
        ctx.prec = 70
        n = Decimal(row["count"])
        r = 1 / n.sqrt()
        reference = float(2 * n * (r - (1 + r).ln()))
    label = engine, row["count"], row["mode"]
    if row["mode"] == "series":
        assert np.isclose(row["probe"], reference, rtol=2e-14, atol=0), label
    if row["mode"] == "series" or engine == "iminuit-patched":
        assert row["migrad_valid"] and row["hesse_valid"] and row["accurate"], label
        assert abs(row["estimate"]) < 1e-3 and abs(row["sigma"] - 1) < 1e-3, label
    return row["probe"] - reference


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    python_rows = [row for n in (1e6, 1e8, 1e10, 1e14) for row in fits(n)]
    if sys.argv[1] == "--candidate":
        runs = [("iminuit-patched", [r for r in python_rows if r["mode"] == "cost"])]
    else:
        with open(sys.argv[1], newline="") as stream:
            runs = [("julia", list(parse(stream))), ("iminuit", python_rows)]
        writer.writerow(("engine", *HEADER, "probe_error"))
    for engine, rows in runs:
        for row in rows:
            error = verify(engine, row)
            writer.writerow((engine, *(row[k] for k in HEADER), f"{error:.12g}"))


if __name__ == "__main__":
    main()
