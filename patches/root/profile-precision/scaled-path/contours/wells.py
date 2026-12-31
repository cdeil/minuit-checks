"""Exact-profile nuisance-well twins based on the published Gaussian example."""

import argparse
import hashlib
import itertools
import json
import math
import struct
import warnings
from collections import Counter

import numpy as np
from _trial import run
from replay import make_function

from likeness import Profile  # isort: skip

TARGET = -math.log(0.32)
make = make_function()
BOUNDS = ((-math.inf, math.inf), (0.1, math.inf), (-math.inf, math.inf))


def fixture(seed, offset, stiffness, coupling, hidden, single, style="compact"):
    """Build a Gaussian FCN and a twin with a second exactly profiled nuisance well."""
    profile = Profile("gauss", seed)
    mu, sigma = profile.center
    minimum = 0.5 * profile.count + profile.count * math.log(sigma)
    source, start, _, _ = make("gauss", seed, np.float32 if single else np.float64)

    def coordinates(x, y):
        return (x - mu) / sigma, math.sqrt(2.0) * (y - sigma) / sigma

    def bend(x, y):
        s, t = coordinates(x, y)
        return coupling * (s + 0.7 * t) / (1.0 + s * s + t * t)

    def physical(x, y):
        s, t = coordinates(x, y)
        q = 0.5 * profile.gap({0: x, 1: y})
        norm = s * s + t * t
        return float(q), 4.0 * s * s * t * t / (norm * norm) if norm > 0 else 0.0

    seen = hashlib.sha256()
    observed = [0]
    distance = [math.inf]

    def callback(x, y, z):
        u = z - bend(x, y)
        d = abs(u - 1.0)
        distance[0] = min(distance[0], d)
        original = source(x, y)
        if style == "compact":
            original += stiffness * (u + 1.0) ** 2
            if hidden and d < 0.24 and y > 0.0:
                observed[0] += 1
                q, modulation = physical(x, y)
                penalty = 0.10 * TARGET - 0.875 * q * modulation
                other = source(x, y) + stiffness * (u - 1.0) ** 2 + penalty
                ratio = d / 0.24
                weight = math.exp(-ratio * ratio / (1.0 - ratio * ratio))
                original = (1.0 - weight) * original + weight * other
        else:
            original += stiffness * (u * u - 1.0) ** 2
            if hidden and y > 0.0:
                q, modulation = physical(x, y)
                penalty = 0.10 * TARGET - 0.875 * q * modulation
                weight = 0.5 + u / (1.0 + u * u)
                original += penalty * weight
        value = float(np.float32(original + offset)) if single else original + offset
        seen.update(struct.pack("dddd", x, y, z, value))
        return value

    def level(x, y):
        q, modulation = physical(x, y)
        return (q + min(0.0, 0.10 * TARGET - 0.875 * q * modulation) * hidden) / TARGET

    # Starting at the observed well avoids deliberately giving the parent a worse basin.
    start = tuple(start.values())
    start += (-1.0 + bend(*start),)
    return callback, level, seen, observed, distance, start, minimum


def evaluate(count, first, style):
    for seed, offset, stiffness, coupling in itertools.product(
        range(first, first + count), (0.0, 512.0, 1024.0), (2.0, 32.0), (0.0, 3.0)
    ):
        for single, hidden in itertools.product((True, False), (False, True)):
            f, level, seen, observed, distance, start, minimum = fixture(
                seed, offset, stiffness, coupling, hidden, single, style
            )
            parent, _, vertices, calls = run(
                f,
                None,
                start,
                (0.025, 0.02, 0.10),
                BOUNDS,
                1.0e-7 if single else 0.0,
                0.5,
                (),
                (0, 1),
                1,
                True,
                None,
                TARGET,
                8,
            )
            errors = [abs(level(x, y) - 1.0) for x, y in vertices]
            alpha = [level(x, y) for x, y in vertices]
            key = (seed, offset, stiffness, coupling, single, hidden)
            row = (
                key,
                parent,
                vertices,
                calls,
                seen.hexdigest(),
                observed[0],
                distance[0],
                errors,
                alpha,
                (parent[2] - minimum - offset) / TARGET,
            )
            print(json.dumps(row, allow_nan=True))


def summarize(before, after):
    def load(path):
        with open(path) as file:
            return {tuple(key): row for key, *row in map(json.loads, file)}

    a = load(before)
    b = load(after)
    assert a.keys() == b.keys()
    stats = Counter()
    worst = (0.0,)
    twin = None
    for key in a:
        x, y = a[key], b[key]
        old, new = len(x[1]) == 8, len(y[1]) == 8
        formal, hidden = key[-2:]
        status = "float" if formal else "double"
        model = "hidden" if hidden else "plain"
        stats[status, model, "complete before"] += old
        stats[status, model, "complete after"] += new
        stats[status, model, "changed complete"] += old and new and x[1] != y[1]
        stats[status, model, "wrong after"] += new and max(y[6]) > 0.03
        stats[status, model, "new"] += new and not old
        stats[status, model, "wrong new"] += new and not old and max(y[6]) > 0.03
        stats[status, model, "costs"] += y[2][0]
        if formal and hidden and new and not old:
            control = b[(*key[:-1], False)]
            precise = b[(*key[:-2], False, True)]
            stats[status, model, "wrong new, correct double"] += (
                max(y[6]) > 0.03 and len(precise[1]) == 8 and max(precise[6]) <= 0.03
            )
            stats[status, model, "identical twin trace"] += control[3] == y[3]
            if control[3] == y[3] and max(y[6]) > 0.03:
                twin = key if twin is None else twin
            worst = max(worst, (max(y[6]), key))
    for k, v in stats.items():
        print(*k, v)
    print("worst new", worst)
    print("twin", twin)
    for name, key in (("twin", twin), ("worst", worst[1] if len(worst) > 1 else None)):
        if key is not None:
            for label, rows in (("before", a), ("after", b)):
                for tag, case in (
                    ("float hidden", key),
                    ("float plain", (*key[:-1], False)),
                    ("double hidden", (*key[:-2], False, True)),
                ):
                    print(name, label, tag, case, rows[case])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=12)
    parser.add_argument("--first", type=int, default=0)
    parser.add_argument("--style", choices=("compact", "rational"), default="compact")
    parser.add_argument("--compare", nargs=2)
    args = parser.parse_args()
    warnings.simplefilter("ignore", RuntimeWarning)
    if args.compare:
        summarize(*args.compare)
    else:
        evaluate(args.count, args.first, args.style)
