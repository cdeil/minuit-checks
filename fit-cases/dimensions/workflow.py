"""A short sequence of checks around the default fit, and a trial on 449 older cases.

The sequence was written after seeing results.md. The older cases in the parent
folder were not used to choose it. Their scoring rule only covers the minimum.
"""

import argparse
import json
import platform
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from iminuit import Minuit

PARENT = Path(__file__).resolve().parent.parent


class Exhausted(Exception):
    pass


def relative_noise(f, x, i, step, up):
    """Noise of the value, relative to what Minuit2 multiplies by its precision."""
    d = np.zeros(len(x))
    d[i] = 1e-7 * max(abs(x[i]), step)
    v = np.array([f(x + k * d) for k in range(9)])
    if not np.all(np.isfinite(v)):
        return 0.0
    return float(np.sqrt(np.mean(np.diff(v, 4) ** 2) / 70) / (abs(v[0]) + up))


def rises(m, f, limits, up):
    """Value after one reported error along up to ten profile directions, in `up`."""
    x, c = np.array(m.values), np.asarray(m.covariance)
    lo = np.array([-np.inf if a is None else a for a, _ in limits], float)
    hi = np.array([np.inf if b is None else b for _, b in limits], float)
    out = []
    for i in np.flatnonzero(np.diag(c) > 0)[:10]:
        d = c[:, i] / np.sqrt(c[i, i])
        for y in (x - d, x + d):
            if np.all((lo <= x - d) & (x + d <= hi)):
                out.append((f(y) - m.fval) / up)
    return out


def checked(
    f,
    start,
    up,
    limits,
    step=None,
    fixed=(),
    use=("inf", "noise", "again", "hesse", "rise"),
):
    """Return the final Minuit object and a map to external coordinates."""
    if "inf" in use:
        raw = f
        f = lambda x: v if np.isfinite(v := raw(x)) else np.inf
    x = np.array(start, float)
    m = Minuit(f, x)
    m.errordef, m.limits = up, limits
    if step is not None:
        m.errors = step
    for i in fixed:
        m.fixed[i] = True
    if "noise" in use:
        i = next(i for i in range(len(x)) if i not in fixed)
        eps = relative_noise(f, x, i, m.errors[i], up)
        if eps > 1e-14:
            m.precision = eps
    m.migrad()
    if "twice" in use or ("again" in use and not m.valid):
        m.migrad()
    if "hesse" in use and m.valid:
        m.hesse()
    if "rise" in use and m.valid and m.covariance is not None:
        r = rises(m, f, limits, up)
        bounded = any(v is not None for pair in limits for v in pair)
        if r and not (0.1 <= min(r) and max(r) <= 10) and not bounded and not fixed:
            w, v = np.linalg.eigh(np.asarray(m.covariance))
            if w.min() > 0:
                x0, a = np.array(m.values), v * np.sqrt(w)
                z = Minuit(lambda z: f(x0 + a @ z), np.zeros(len(x)))
                z.errordef, z.errors = up, 1.0
                z.precision = m.precision
                z.migrad()
                if z.valid:
                    return z, lambda z: x0 + a @ z, a
    return m, lambda x: x, None


VARIANTS = {
    "default": (),
    "inf": ("inf",),
    "noise": ("noise",),
    "again": ("again",),
    "twice": ("twice",),
    "hesse": ("hesse",),
    "rise": ("rise",),
    "checked": ("inf", "noise", "again", "hesse", "rise"),
}


def older():
    sys.path.insert(0, str(PARENT))
    # The parent folder has a module called cases as well.
    here = str(Path(__file__).resolve().parent)
    sys.path[:] = [p for p in sys.path if p not in ("", here)]
    from bounded.fixtures import suite as bounded
    from cases import suite
    from classic.fixtures import suite as classic
    from drive import SEEDS
    from holdout.fixtures import suite as holdout

    for name, group in {
        "main": suite(SEEDS),
        "holdout": holdout(),
        "bounded": bounded(),
        "classic": classic(),
    }.items():
        for c in group:
            yield name, c


CACHE = []


def work(job):
    k, variant, cap = job
    np.seterr(all="ignore")
    if not CACHE:
        CACHE.extend(older())
    group, c = CACHE[k]
    n = 0

    def f(x):
        nonlocal n
        if n >= cap:
            raise Exhausted
        n += 1
        return float(c.f(np.asarray(x)))

    limits = c.bounds or [(None, None)] * len(c.start)
    row = {"group": group, "case": c.name, "n": len(c.start), "variant": variant}
    row["system"] = platform.machine()
    try:
        m, back, _ = checked(
            f, c.start, c.up, limits, c.step, c.fixed, VARIANTS[variant]
        )
        x = back(np.array(m.values))
        row |= {"valid": bool(m.valid), "accurate": bool(m.accurate)}
        row["reached"] = bool(c.reached(x, float(c.f(x))))
    except Exhausted:
        row |= {"valid": False, "accurate": False, "reached": False, "capped": True}
    except (ValueError, RuntimeError, np.linalg.LinAlgError) as e:
        row |= {
            "valid": False,
            "accurate": False,
            "reached": False,
            "raised": str(e)[:99],
        }
    return row | {"nfcn": n}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True)
    p.add_argument("--cap", type=int, default=100_000)
    a = p.parse_args()
    total = sum(1 for _ in older())
    jobs = [(k, v, a.cap) for k in range(total) for v in VARIANTS]
    with ProcessPoolExecutor(6) as pool, open(a.output, "w") as out:
        for row in pool.map(work, jobs, chunksize=6):
            out.write(json.dumps(row) + "\n")


if __name__ == "__main__":
    main()
