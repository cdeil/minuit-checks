"""Endpoint and FCN trace comparison for pure Python Minuit and iminuit."""

import argparse
import csv
import itertools


def objective(name, p):
    if name == "quad4":
        return sum(x * x for x in p)
    return sum(100 * (y - x * x) ** 2 + (1 - x) ** 2 for x, y in itertools.pairwise(p))


def run(case, strategy, tol, maxcalls, start, errors, engine):
    recorded = []

    def fcn(params):
        recorded.append(tuple(map(float, params)))
        return objective(case, params)

    if engine == "cpp-python":
        from iminuit import Minuit

        fit = Minuit(fcn, start)
        fit.strategy, fit.tol, fit.errors, fit.print_level = strategy, tol, errors, -1
        fit.migrad(ncall=maxcalls or None, iterate=1, use_simplex=False)
        valid, fval, edm, nfcn, values = (
            fit.valid,
            fit.fval,
            fit.fmin.edm,
            fit.nfcn,
            list(fit.values),
        )
    elif engine == "pure-python-2":
        from pyminuit import Minuit

        fit = Minuit(fcn, start, strategy=strategy, tol=tol)
        fit.errors = errors
        fit.migrad(ncall=maxcalls, iterate=1, use_simplex=False)
        valid, fval, edm, nfcn, values = (
            fit.valid,
            fit.fval,
            fit.fmin.edm,
            fit.nfcn,
            list(fit.values),
        )
    else:
        from pyminuit.program.commands import Program

        fit = Program(lambda n, gradient, values, flag: fcn(values), say=lambda _: None)
        fit.execute("SET PRINT", [-1])
        fit.execute("SET STRATEGY", [strategy])
        for i, (x, err) in enumerate(zip(start, errors, strict=True)):
            assert fit.define(i, f"p{i}", x, err) == 0
        code = fit.execute("MIGRAD", [maxcalls, tol])
        assert fit.strategy == strategy
        valid, fval, edm, nfcn = (
            fit.converged == 1 and code == 0,
            fit.amin,
            fit.edm,
            fit.calls,
        )
        values = [fit.value(i)[0] for i in range(len(start))]
    print(
        "RESULT", engine, case, valid, fval, edm, nfcn, len(recorded), *values, sep="\t"
    )
    for i, row in enumerate(recorded):
        print("FCN", engine, case, i, *row, sep="\t")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases")
    parser.add_argument(
        "engine", choices=["cpp-python", "pure-python-2", "pure-python-1"]
    )
    args = parser.parse_args()
    with open(args.cases, newline="") as source:
        for case, strategy, tol, maxcalls, start, errors in csv.reader(
            source, delimiter="\t"
        ):
            run(
                case,
                int(strategy),
                float(tol),
                int(maxcalls),
                list(map(float, start.split(","))),
                list(map(float, errors.split(","))),
                args.engine,
            )


if __name__ == "__main__":
    main()
