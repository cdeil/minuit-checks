"""Common validation sample keys. Missing files must fail a comparison."""

import re
from itertools import product
from pathlib import Path

MODES = (
    ("float", "1e-7", 4),
    ("noise", "1e-7", 4),
    ("float", "1e-10", 4),
    ("exact", "8.88e-16", 8),
    ("exact", "8.88e-16", 10),
    ("exact", "8.88e-16", 12),
    ("zero", "0", 4),
)


def validate(name):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        raise ValueError(f"Expected a short build name, got {name!r}")
    return name


def shards(follow, quick=False):
    selected = MODES[:3] if quick else MODES[:6]
    if follow:
        selected += MODES[6:]
    return product(selected, range(3))


def sample(name, shard, follow):
    (mode, precision, power), strategy = shard
    action = "follow" if follow else "only"
    return (
        Path("measure")
        / f"{validate(name)}-{mode}-{precision}-{power}-{strategy}-{action}.tsv"
    )
