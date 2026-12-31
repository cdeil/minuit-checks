"""How often do the readings of "three highest order digits" disagree?

The packages were read, not run. Each entry is our own model of the rule that its public
source and tests describe. Input: 100 000 errors with 5 random digits.
"""

import random
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal


def cut(m):  # the digits as they are
    return int(m)


def nearest(m):  # rounded to three digits first
    return int(m.quantize(Decimal(1), rounding=ROUND_HALF_EVEN))


def show(m, three):
    if three <= 354:
        return m.quantize(Decimal("1E1"), rounding=ROUND_HALF_UP)
    if three <= 949:
        return m.quantize(Decimal("1E2"), rounding=ROUND_HALF_UP)
    return Decimal(1000)


def sigfig_like(m):  # two digits first, one digit if they exceed 35
    two = m.quantize(Decimal("1E1"), rounding=ROUND_HALF_UP)
    return two if two <= 350 else m.quantize(Decimal("1E2"), rounding=ROUND_HALF_UP)


models = {
    "digits as they are (iminuit, uncertainties, sciform, postinfer)": lambda m: show(
        m, cut(m)
    ),
    "rounded to three digits first (scinum, R errors, pdground, NativeMinuit.jl)": lambda m: (
        show(m, nearest(m))
    ),
    "two digits, cutoff 35 (sigfig, style PDG)": sigfig_like,
}
rng = random.Random(1)
sample = [Decimal(rng.randrange(10000, 100000)) / 100 for _ in range(100_000)]
edges = [
    Decimal(x)
    for x in (
        "354",
        "354.4",
        "354.5",
        "354.9",
        "355",
        "949",
        "949.4",
        "949.5",
        "949.9",
        "950",
        "999",
        "999.6",
    )
]
print("error".ljust(78), *(f"{x!s:>6}" for x in edges))
base = None
for name, f in models.items():
    out = [f(m) for m in sample]
    base = base or out
    print(
        name.ljust(78),
        *(f"{int(f(x)):>6}" for x in edges),
        f"  {sum(a != b for a, b in zip(out, base, strict=True))} of 100000 differ",
    )
