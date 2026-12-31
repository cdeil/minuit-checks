import csv
import math
import sys
from collections import defaultdict
from pathlib import Path


def scaled_error(actual, expected):
    if math.isnan(expected):
        return 0.0 if math.isnan(actual) else math.inf
    if not math.isfinite(actual):
        return math.inf
    return abs(actual - expected) / (1 + abs(expected))


def compare(path):
    checks = defaultdict(list)
    fits = defaultdict(list)
    good = set()
    controls = []
    with path.open() as stream:
        for row in csv.reader(stream):
            kind = row[0]
            if kind == 'fit':
                extended, mode = row[2:4]
                fit_ok, result_valid = map(int, row[4:6])
                expected, actual, expected_covariance, covariance = map(float, row[6:])
                covariance_error = abs(covariance / expected_covariance - 1)
                accurate = (
                    fit_ok and result_valid and scaled_error(actual, expected) < 1e-3 and covariance_error < 0.02
                )
                fits[extended, mode].append((fit_ok, result_valid, accurate, covariance_error))
                if accurate:
                    good.add(tuple(row[1:4]))
                if mode == '0':
                    controls.append(row)
                continue

            extended, mode = row[3:5]
            if kind == 'objective':
                expected, actual = map(float, row[-2:])
                checks[kind, extended, mode].append(scaled_error(actual, expected))
            else:
                expected, difference, supplied = map(float, row[-3:])
                checks['difference', extended, mode].append(scaled_error(difference, expected))
                checks['supplied', extended, mode].append(scaled_error(supplied, expected))

    print(path.name)
    print('check,extended,mode,matching,total,max_finite_scaled_error')
    for (kind, extended, mode), errors in sorted(checks.items()):
        tolerance = 1e-12 if kind == 'objective' else 5e-8
        matched = sum(error <= tolerance for error in errors)
        maximum = max((error for error in errors if math.isfinite(error)), default=math.nan)
        print(f'{kind},{extended},{mode},{matched},{len(errors)},{maximum:.3g}')
    print('extended,weighted,fit_success,result_valid,accurate,total,max_relative_covariance_error')
    for (extended, mode), values in sorted(fits.items()):
        success, valid, accurate, covariance_errors = zip(*values)
        print(f'{extended},{mode},{sum(success)},{sum(valid)},{sum(accurate)},{len(values)},'
              f'{max(covariance_errors):.3g}')
    return good, controls


def main():
    if len(sys.argv) < 2:
        raise SystemExit('usage: compare.py BASELINE.csv [CANDIDATE.csv ...]')
    reference, *others = map(Path, sys.argv[1:])
    baseline_good, baseline_controls = compare(reference)
    for path in others:
        good, controls = compare(path)
        print(f'Previously accurate fits lost: {len(baseline_good - good)}')
        print(f'Identical unweighted fit rows: {sum(a == b for a, b in zip(baseline_controls, controls))}'
              f'/{len(baseline_controls)}')


if __name__ == '__main__':
    main()
