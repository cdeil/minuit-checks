"""Evaluate all orders of the three coupled least-squares fixes."""

import sys
from itertools import permutations
from pathlib import Path

from score import good, load


def main(root):
    passed = {}
    paths = {
        "": "base",
        "W": "bin-data-weights",
        "I": "chi2-integral-volume",
        "P": "pearson-derivatives",
        "IP": "combined",
        "IPW": "all",
        "IW": "chi2-integral-volume-copy",
        "PW": "pearson-derivatives-copy",
    }
    reference = None
    for changes, topic in paths.items():
        designs, fits = load(root / topic / "main.csv")
        keys = {k for k in fits if designs[k[0]][0] < 3}
        if reference is None:
            reference = keys
        if reference != keys:
            raise ValueError(f"Different records in {topic}")
        passed[changes] = {k for k in keys if good(fits[k])}
        print(
            changes or "-",
            len(passed[changes]),
            "of",
            len(keys),
            "loss against original",
            len(passed[""] - passed[changes]),
        )
    for sequence in permutations("IPW"):
        current = ""
        for letter in sequence:
            updated = "".join(sorted(current + letter))
            print(
                "".join(sequence),
                current or "-",
                updated,
                "gain",
                len(passed[updated] - passed[current]),
                "loss",
                len(passed[current] - passed[updated]),
            )
            current = updated


if __name__ == "__main__":
    main(Path(sys.argv[1]))
