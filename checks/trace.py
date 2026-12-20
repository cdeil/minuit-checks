"""Record objective evaluations for the interactive contour plot."""

import json
from pathlib import Path

from iminuit import Minuit


def record(method):
    calls = []

    def f(x, y):
        calls.append([round(x, 8), round(y, 8)])
        return x**2 + ((y - 0.45 * x - 0.18 * x**2) / 0.55) ** 2

    m = Minuit(f, x=-2.7, y=1.6)
    if method in ("hesse", "minos"):
        m.migrad()
        calls.clear()
    getattr(m, method)()
    return calls


if __name__ == "__main__":
    traces = {name: record(name) for name in ("migrad", "simplex", "hesse", "minos")}
    output = Path(__file__).resolve().parents[1] / "docs" / "calls.json"
    output.write_text(json.dumps(traces, separators=(",", ":")) + "\n")
