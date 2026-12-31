"""Calls made by Minuit.migrad(ncall=N) relative to N, and the fits that depend on a larger number.

Prints one TSV row per fit. Minuit2 also prints errors to stdout, so keep only the lines with
a tab. Compare two builds with --compare A B.
"""

import csv
import sys
import warnings

import numpy as np
from iminuit import Minuit

warnings.simplefilter("ignore")


def objectives(n):
    c = 0.3 * (1 + np.arange(n))
    yield "quadratic", lambda x: np.sum((x - c) ** 2) + 0.8 * np.sum(x[1:] * x[:-1])
    yield "rosenbrock", lambda x: np.sum((1 - x) ** 2) + 100 * np.sum((x[1:] - x[:-1] ** 2) ** 2)
    yield "flat", lambda x: np.sum((x - c)[:-1] ** 2)
    yield "log", lambda x: 2 * np.sum(x - 3 * np.log(x))
    yield "wells", lambda x: np.sum(3 * (x**2 - 1) ** 2 + 0.4 * x)
    yield "rounded", lambda x: np.round(np.sum((x - c) ** 2), 3)
    yield "rounded rosenbrock", lambda x: np.round(np.sum((1 - x) ** 2) + 100 * np.sum((x[1:] - x[:-1] ** 2) ** 2), 5)
    yield "kinks", lambda x: np.sum(np.abs(x - c))
    yield "quartic", lambda x: np.sum((x - c) ** 4) + 10 * np.sum((x[1:] - x[:-1]) ** 4)


def main():
    out = csv.writer(sys.stdout, delimiter="\t")
    out.writerow("objective n seed strategy ncall nfcn valid limit fval".split())
    np.seterr(all="ignore")
    for n in (2, 3, 5):
        for name, f in objectives(n):
            for seed in range(20):
                start = np.random.default_rng(seed).uniform(-2, 2, n)
                if name == "log":
                    start = np.abs(start) + 0.1
                for strategy in (0, 1):
                    for ncall in (None, 30, 100, 300, 1000):
                        m = Minuit(f, start)
                        m.errordef = 1
                        m.strategy = strategy
                        m.migrad(ncall=ncall)
                        out.writerow([name, n, seed, strategy, ncall or 0, m.nfcn, m.valid, m.fmin.has_reached_call_limit, repr(float(m.fval))])


def compare(a, b):
    a, b = (list(csv.DictReader(open(p), delimiter="\t")) for p in (a, b))
    print("| ncall | fits | above 1.5 x ncall | above 3 x ncall | most calls | valid | new: above 1.5 x | above 3 x | most calls | valid | lost valid | gained |")
    print("|---" + "|---:" * 11 + "|")
    for ncall in sorted({int(r["ncall"]) for r in a}):
        cells = [str(ncall) if ncall else "None"]
        pairs = [(x, y) for x, y in zip(a, b) if int(x["ncall"]) == ncall]
        cells.append(len(pairs))
        for i in (0, 1):
            calls = np.array([int(p[i]["nfcn"]) for p in pairs])
            cells += [sum(calls > f * ncall) if ncall else "" for f in (1.5, 3)]
            cells += [max(calls), sum(p[i]["valid"] == "True" for p in pairs)]
        cells.append(sum(x["valid"] == "True" and y["valid"] != "True" for x, y in pairs))
        cells.append(sum(x["valid"] != "True" and y["valid"] == "True" for x, y in pairs))
        print("| " + " | ".join(map(str, cells)) + " |")
    same = [x == y for x, y in zip(a, b) if x["ncall"] == "0"]
    print(f"\nncall=None: {sum(same)} of {len(same)} fits identical")


if __name__ == "__main__":
    compare(*sys.argv[2:]) if len(sys.argv) > 1 else main()
