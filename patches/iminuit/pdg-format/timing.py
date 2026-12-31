"""Time old and new version: python timing.py old.py new.py"""

import sys
import timeit

from compare_previous import load

for p in sys.argv[1:3]:
    m = load(p, "m")
    for a in (
        (2.3456, 0.123),
        (1.23456789, 0.0123456, -0.0123, 0.0145),
        (2.3456e-9, (1.2e-10, 1.3e-10), 3e-10),
    ):
        print(
            p.split("/")[-1],
            a,
            f"{min(timeit.repeat(lambda: m.pdg_format(*a), number=20000, repeat=5)) / 20000 * 1e6:.1f} us",
        )
