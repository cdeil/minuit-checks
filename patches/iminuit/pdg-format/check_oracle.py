"""Compare iminuit.pdg_format with the independent reference.

python check_oracle.py path/to/pdg_format.py
"""

import importlib.util
import random
import re
import sys
from fractions import Fraction

from oracle import reference

spec = importlib.util.spec_from_file_location("candidate", sys.argv[1])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
N = int(sys.argv[2]) if len(sys.argv) > 2 else 200_000

# no stripping of zeros, so that the last digit can be read off
plain = (" L%s", " U%s", " S%s", " (%s)", "%s E%i", False, None)
count = {}
failures = {}


def read(text):
    body, _, power = text.partition(" E")
    power = int(power or 0)
    numbers = [re.sub("[LUS]", "", x) for x in body.split()]
    values = [Fraction(x) * Fraction(10) ** power for x in numbers]
    # digits after the point; without a point the last digit may be a filler zero
    lasts = {power - len(x.partition(".")[2]) for x in numbers}
    return values, lasts, all("." in x for x in numbers), power


def check(group, value, *errors, **kwargs):
    count[group] = count.get(group, 0) + 1
    try:
        got, lasts, point, power = read(
            module.pdg_format(value, *errors, format=plain, **kwargs)
        )
    except Exception as exc:
        failures.setdefault(group, []).append((value, errors, repr(exc)))
        return
    flat = [x for e in errors for x in (e if isinstance(e, tuple) else (e,))]
    leading = None
    if "leader" in kwargs:
        e = errors[kwargs["leader"]]
        leading = e if isinstance(e, tuple) else (e,)
    last, want = reference(value, flat, leading)
    if isinstance(errors[0], tuple):  # lower errors are printed with their sign
        i = 1
        for e in errors:
            if isinstance(e, tuple):
                want[i] = -abs(want[i])
                i += 1
            i += 1
    ok = got == want and (lasts == {last} if point else last >= power)
    if not ok:
        failures.setdefault(group, []).append(
            (value, errors, kwargs, module.pdg_format(value, *errors, **kwargs))
        )


for n in range(100, 1000):
    for e in range(-30, 31):
        for tail in ("", "0001", "4999", "5", "5001", "9999", "999999999"):
            check("mantissas", 1.0, float(f"{n}{tail}e{e - len(tail)}"))
            check(
                "mantissas",
                float(f"{n}{tail}e{e - len(tail)}"),
                float(f"{n}{tail}e{e - len(tail)}"),
            )

rng = random.Random(1)


def uniform(lo, hi):
    return rng.choice((-1, 1)) * 10 ** rng.uniform(lo, hi)


for _ in range(N):
    check("17 digits", uniform(-12, 12), abs(uniform(-12, 12)))
    s = lambda k: float(f"{rng.randrange(1, 10**k)}e{rng.randint(-9, 6)}")
    check("short decimals", s(5), s(3))
    check("several errors", s(5), s(3), s(4), s(4), leader=rng.randrange(3))
    check("pairs", s(5), (s(3), s(4)), s(4), leader=rng.randrange(2))
for _ in range(N // 40):
    v, a = uniform(-323, 308), abs(uniform(-323, 308))
    check("full range of float", v, a)
    check(
        "subnormal",
        5e-324 * rng.randrange(-(10**6), 10**6),
        5e-324 * rng.randrange(1, 10**6),
    )

for group, n in count.items():
    bad = failures.get(group, [])
    print(
        f"{group:22s} {n:8d} calls {len(bad):8d} differ",
        *(str(x)[:150] for x in bad[:3]),
        sep="\n    " if bad else "",
    )
