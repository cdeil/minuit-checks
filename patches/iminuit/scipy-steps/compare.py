"""Compare pass transitions for two runs of a SciPy/HESSE grid."""

from argparse import ArgumentParser
from pathlib import Path


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--details", action="store_true")
    args = parser.parse_args()
    before = args.baseline.read_text().splitlines()
    after = args.candidate.read_text().splitlines()
    assert before[0] == after[0]
    fields = before[0].split()
    outcome = fields.index("outcome")
    if fields[0] == "sample":
        keys = range(7)
        error = fields.index("sigma")
    elif fields[-1] == "index":
        keys = [len(fields) - 1]
        error = fields.index("relative_error")
    else:
        keys = range(4, len(fields))
        error = fields.index("relative_error")
    expected = 1.0 if fields[error] == "sigma" else 0.0
    gained = lost = passed_before = precision_losses = 0
    for old, new in zip(before[1:], after[1:], strict=True):
        a, b = old.split(), new.split()
        assert all(a[k] == b[k] for k in keys)
        base_pass = a[outcome] == "pass"
        changed_pass = b[outcome] == "pass"
        passed_before += base_pass
        gained += changed_pass and not base_pass
        lost += base_pass and not changed_pass
        if base_pass and changed_pass:
            precision_losses += (
                abs(float(a[error]) - expected)
                < 0.005
                <= abs(float(b[error]) - expected)
            )
        if args.details and base_pass and not changed_pass:
            print("lost", old, "=>", new)
    print(
        f"{len(before) - 1} fits, {passed_before} baseline passes, "
        f"{gained} gained, {lost} lost, {precision_losses} lost at 0.5% among passes"
    )


if __name__ == "__main__":
    main()
