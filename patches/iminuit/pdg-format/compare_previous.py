"""Compare two versions of iminuit/pdg_format.py call by call and explain differences.

python compare_previous.py old.py new.py [number of random calls]
"""

import importlib.util
import itertools
import math
import random
import re
import sys
from collections import Counter

from oracle import digits, is_tie, last_digit


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


old, new = load(sys.argv[1], "old"), load(sys.argv[2], "new")
N = int(sys.argv[3]) if len(sys.argv) > 3 else 1_000_000
plain = (" L%s", " U%s", " S%s", " (%s)", "%s E%i", False, None)
formats = {
    "term": (old.term, new.term),
    "latex": (old.latex, new.latex),
    "plain": (plain, plain),
}
nan, inf = math.nan, math.inf


def call(module, k, value, errors, kwargs, fmt):
    try:
        return module.pdg_format(value, *errors, format=formats[fmt][k], **kwargs)
    except Exception as exc:
        return f"raises {type(exc).__name__}"


def negative(x):
    return math.copysign(1, x) < 0 and not math.isnan(x)


def group(errors):
    """Return uncertainties as tuples of numbers, and whether the input is well formed."""
    errors, result, regular = list(errors), [], True
    while errors:
        x = errors.pop(0)
        if isinstance(x, tuple):
            result.append(x)
            regular &= not negative(x[1])
        elif (
            negative(x)
            and errors
            and not isinstance(errors[0], tuple)
            and not negative(errors[0])
        ):
            result.append((x, errors.pop(0)))
        else:
            result.append((x,))
            regular &= not negative(x)
    return result, regular


def explain(value, errors, kwargs, a, b):
    """Name the defect of the old version. Order: most specific first."""
    if a.startswith("raises"):
        return a + " before" if not b.startswith("raises") else "other exception"
    groups, regular = group(errors)
    if not regular:
        return "negative or -0.0 error without a partner"
    if any(len(g) == 2 and not math.isfinite(g[0]) for g in groups):
        return "infinite or NaN lower error"
    numbers = [value, *(x for g in groups for x in g)]
    i = kwargs.get("leader")
    leading = [x for g in groups for x in g] if i is None else groups[i]
    usable = [x for x in leading if x and math.isfinite(x)]
    if usable:
        smallest = min(usable, key=abs)
        last = last_digit(smallest)
    elif kwargs.get("exp") is not None:
        return "exp ignored without a valid error"
    elif value and math.isfinite(value):
        n, p = digits(value)
        last = len(str(n)) + p - 1 - 4
    else:
        return (
            "integer lower error shown as float"
            if any(type(x) is int for x in numbers)
            else "UNEXPLAINED"
        )
    finite = [x for x in numbers if math.isfinite(x)]
    if any(is_tie(x, last) for x in finite):
        return "tie"
    if any(
        len(re.sub(r"\D", "", x).lstrip("0")) >= 16 for x in re.findall(r"[\d.]+", a)
    ):
        return "binary noise in the shown digits"
    if re.sub(r"-0(?![.\d])", "0", a, count=1) == b:
        return "value shown as -0"
    return "UNEXPLAINED"


def run(title, calls):
    total, found, example = 0, Counter(), {}
    for value, errors, kwargs, fmt in calls:
        total += 1
        a = call(old, 0, value, errors, kwargs, fmt)
        b = call(new, 1, value, errors, kwargs, fmt)
        if a != b:
            why = explain(value, errors, kwargs, a, b)
            found[why] += 1
            size = (
                len(repr((value, errors, kwargs)))
                + 100 * (fmt == "plain")
                + 20 * (fmt == "latex")
            )
            if why not in example or size < example[why][0]:
                example[why] = size, (value, errors, kwargs, fmt), a[:70], b[:70]
    print(f"\n{title}: {total} calls, {sum(found.values())} differ")
    for why, n in found.most_common():
        _, c, a, b = example[why]
        print(
            f"  {n:7d}  {why}\n           {c}\n             before: {a}\n             after:  {b}"
        )


def random_calls(n, number, seed):
    rng = random.Random(seed)
    for _ in range(n):
        value = rng.choice((-1, 1)) * number(rng, 5)
        errors, groups = [], 0
        for _ in range(rng.choice((1, 1, 2, 3))):
            groups += 1
            kind = rng.randrange(4)
            if kind == 0:
                errors.append((number(rng, 3), number(rng, 3)))
            elif kind == 1:
                errors += [-number(rng, 3), number(rng, 3)]
            else:
                errors.append(number(rng, 3))
        kwargs = {}
        if rng.random() < 0.3:
            kwargs["leader"] = rng.randrange(groups)
        if rng.random() < 0.3:
            kwargs["exp"] = rng.randint(-6, 6)
        if rng.random() < 0.3:
            kwargs["labels"] = [
                rng.choice(("stat", "sys", r"_\mathrm{a}", "^b", "<sub>"))
                for _ in range(groups)
            ]
        yield value, errors, kwargs, rng.choice(("term", "latex", "plain"))


special = [
    0,
    0.0,
    -0.0,
    nan,
    math.copysign(nan, -1),
    inf,
    -inf,
    1,
    -1,
    0.3,
    -0.3,
    41.0,
    -1234.0,
]


def structured():
    shapes = [
        lambda a: [a[0]],
        lambda a: [(a[0], a[1])],
        lambda a: [a[0], a[1]],
        lambda a: [a[0], a[1], a[2]],
        lambda a: [(a[0], a[1]), a[2]],
        lambda a: [a[0], (a[1], a[2])],
    ]
    need = [1, 2, 2, 3, 3, 3]
    for shape, n in zip(shapes, need):
        for value in special:
            for a in itertools.product(special, repeat=n):
                errors = shape(a)
                for kwargs in ({}, {"leader": 0}, {"exp": 0}, {"exp": 3}):
                    for fmt in ("term", "latex"):
                        yield value, errors, kwargs, fmt


if __name__ == "__main__":
    # numbers from a computation have about 17 digits, errors and value differ by up to 1e8
    run(
        "computed numbers",
        random_calls(N * 3 // 4, lambda r, k: 10 ** r.uniform(-4, 4), 1),
    )
    run(
        "computed numbers with a common scale",
        (
            (
                v * s,
                [
                    tuple(x * s for x in e) if isinstance(e, tuple) else e * s
                    for e in es
                ],
                k,
                f,
            )
            for (v, es, k, f), s in zip(
                random_calls(N // 4, lambda r, k: 10 ** r.uniform(-3, 3), 2),
                (
                    10 ** random.Random(3 + i).uniform(-30, 30)
                    for i in itertools.count()
                ),
            )
        ),
    )
    run(
        "short decimal numbers",
        random_calls(
            N // 2, lambda r, k: float(f"{r.randrange(1, 10**k)}e{r.randint(-6, 3)}"), 4
        ),
    )
    run("zero, NaN, infinity and signs in every position", structured())
