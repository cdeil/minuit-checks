"""Score exact profiles from the bundled smooth C++ panel."""

import argparse
import os
import runpy
from pathlib import Path

research = Path(os.environ["MINUIT_RESEARCH"])
oracle = runpy.run_path(str(research / "smooth/score.py"))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    oracle["check_oracle"]()
    read, profile, compare = (oracle[name] for name in ("read", "Profile", "compare"))
    baseline, candidate = read(args.baseline), read(args.candidate)
    for single in (1, 0):
        print("single precision", single)
        compare(
            [key for key in baseline if profile(key).single == single],
            baseline,
            candidate,
            detail=True,
        )
