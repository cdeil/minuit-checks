"""Small numerical fixtures for all 27 NIST StRD nonlinear regressions.

Data source: https://www.itl.nist.gov/div898/strd/nls/nls_main.shtml
Run this file to verify the fixtures. Use --restore to fetch the originals.
"""

import hashlib
import json
import re
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
SOURCE = "https://www.itl.nist.gov/div898/strd/nls/data/LINKS/DATA/"
FIXTURE = HERE / "nist.json"
NAMES = [
    "Misra1a",
    "Chwirut2",
    "Chwirut1",
    "Lanczos3",
    "Gauss1",
    "Gauss2",
    "DanWood",
    "Misra1b",
    "Kirby2",
    "Hahn1",
    "Nelson",
    "MGH17",
    "Lanczos1",
    "Lanczos2",
    "Gauss3",
    "Misra1c",
    "Misra1d",
    "Roszman1",
    "ENSO",
    "MGH09",
    "Thurber",
    "BoxBOD",
    "Rat42",
    "MGH10",
    "Eckerle4",
    "Rat43",
    "Bennett5",
]


def parse(raw):
    text = raw.decode("ascii")
    params = [
        list(map(float, s.split()))
        for s in re.findall(r"^\s*b\d+\s*=([^\n]+)", text, re.MULTILINE)
    ]
    a, b, solution, sd = zip(*params, strict=True)
    rss = float(re.search(r"Residual Sum of Squares:\s*(\S+)", text)[1])
    size = int(re.search(r"Number of Observations:\s*(\d+)", text)[1])
    rows = [
        list(map(float, line.split()))
        for line in text.splitlines()[60:]
        if line.strip()
    ]
    assert len(rows) == size and len(set(map(len, rows))) == 1
    return {
        "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes": len(raw),
        "starts": [list(a), list(b)],
        "solution": list(solution),
        "sd": list(sd),
        "rss": rss,
        "rows": rows,
    }


def restore(cache):
    import urllib.request

    cache.mkdir(parents=True, exist_ok=True)
    old = json.loads(FIXTURE.read_text()) if FIXTURE.exists() else {}
    records = []
    for name in NAMES:
        path = cache / (name + ".dat")
        if not path.exists():
            with urllib.request.urlopen(SOURCE + path.name, timeout=30) as response:
                raw = response.read()
            if name in old and hashlib.sha256(raw).hexdigest() != old[name]["sha256"]:
                raise ValueError(f"{name} source changed")
            path.write_bytes(raw)
        entry = parse(path.read_bytes())
        if name in old and entry != old[name]:
            raise ValueError(f"{name} fixture or source changed")
        records.append(
            json.dumps(name)
            + ":"
            + json.dumps(entry, separators=(",", ":"), allow_nan=False)
        )
    FIXTURE.write_text("{\n" + ",\n".join(records) + "\n}\n")


def model(name, x, p):
    a, b, *_ = p
    if name in ("Misra1a", "BoxBOD"):
        return -a * np.expm1(-b * x)
    if name.startswith("Chwirut"):
        return np.exp(-a * x) / (b + p[2] * x)
    if name.startswith("Lanczos"):
        return sum(c * np.exp(-d * x) for c, d in zip(p[::2], p[1::2]))
    if name.startswith("Gauss"):
        return a * np.exp(-b * x) + sum(
            p[j] * np.exp(-(((x - p[j + 1]) / p[j + 2]) ** 2)) for j in (2, 5)
        )
    if name == "DanWood":
        return a * x**b
    if name == "Misra1b":
        return a * (1 - (1 + b * x / 2) ** -2)
    if name == "Misra1c":
        return a * (1 - 1 / np.sqrt(1 + 2 * b * x))
    if name == "Misra1d":
        return a * b * x / (1 + b * x)
    if name in ("Kirby2", "Hahn1", "Thurber"):
        k = (len(p) + 1) // 2
        poly = np.polynomial.polynomial.polyval
        return poly(x, p[:k]) / poly(x, [1, *p[k:]])
    if name == "Nelson":
        return a - b * x[0] * np.exp(-p[2] * x[1])
    if name == "MGH17":
        return a + b * np.exp(-x * p[3]) + p[2] * np.exp(-x * p[4])
    if name == "Roszman1":
        return a - b * x - np.arctan(p[2] / (x - p[3])) / np.pi
    if name == "ENSO":
        return a + sum(
            c * np.cos(2 * np.pi * x / period) + d * np.sin(2 * np.pi * x / period)
            for period, c, d in ((12, b, p[2]), p[3:6], p[6:9])
        )
    if name == "MGH09":
        return a * (x**2 + b * x) / (x**2 + p[2] * x + p[3])
    if name == "MGH10":
        return a * np.exp(b / (x + p[2]))
    if name in ("Rat42", "Rat43"):
        exponent = 1 if name == "Rat42" else 1 / p[3]
        return a * np.exp(-exponent * np.logaddexp(0.0, b - p[2] * x))
    if name == "Eckerle4":
        return (a / b) * np.exp(-0.5 * ((x - p[2]) / b) ** 2)
    if name == "Bennett5":
        return a * (b + x) ** (-1 / p[2])
    raise KeyError(name)


def residual(name, entry):
    y, *xs = np.array(entry["rows"]).T
    if name == "Nelson":
        y = np.log(y)
    x = xs[0] if len(xs) == 1 else xs
    return lambda p: model(name, x, p) - y


def verify():
    entries = json.loads(FIXTURE.read_text())
    assert list(entries) == NAMES
    for name, entry in entries.items():
        r = residual(name, entry)
        v = r(np.array(entry["solution"]))
        rss = float(v @ v)
        print(name, f"{rss:.10g}", f"{entry['rss']:.10g}")
        # The printed parameters have finite precision, especially relevant to Lanczos1.
        assert np.isclose(rss, entry["rss"], rtol=2e-8, atol=1e-18), name
        for start in entry["starts"]:
            assert np.all(np.isfinite(r(np.array(start)))), name


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--restore", type=Path, help="directory for original .dat files"
    )
    options = parser.parse_args()
    if options.restore:
        restore(options.restore)
    verify()
