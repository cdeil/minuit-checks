"""One exact quadratic with and without a constant subtracted."""

from itertools import product


def cases():
    return product(
        (0, 1, 2),
        (-2.99, -2.9, -2.5, 0.0, 2.5, 2.9, 2.99),
        (0.0001, 0.001, 0.01, 0.1, 0.6, 1.0),
        (0.0075, -0.75, 1.5),
        (0.001, 0.01, 0.1),
        (0, 1),
    )


def compare(paths):
    reference = set()
    print("engine pass plain offset new lost false_ok good_error calls")
    example = (0, -2.9, 0.01, 0.0075, 0.01, 1)
    for i, path in enumerate(paths):
        passed = set()
        bad = accuracy = calls = 0
        with open(path) as f:
            rows = (line.split() for line in f if line.lstrip().startswith("fit "))
            for key, row in zip(cases(), rows, strict=True):
                _, _, _, goal, sigma, _ = key
                _, value, error, valid, _, count = row
                calls += int(count)
                if key == example:
                    print("  shifted example", path, *row)
                if int(valid) != 1:
                    continue
                if abs(float(value) - goal) <= 0.1 * sigma:
                    passed.add(key)
                    accuracy += abs(float(error) / sigma - 1) <= 0.01
                else:
                    bad += 1
        if not i:
            reference = passed
        shifted = sum(case[-1] for case in passed)
        print(
            path,
            len(passed),
            len(passed) - shifted,
            shifted,
            len(passed - reference),
            len(reference - passed),
            bad,
            accuracy,
            calls,
        )


if __name__ == "__main__":
    import sys

    if sys.argv[1:]:
        compare(sys.argv[1:])
    else:
        for case in cases():
            print(*case)
