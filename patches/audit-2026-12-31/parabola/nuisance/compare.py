import csv
import pathlib
import sys
from collections import defaultdict

ERRORS = ("level_error", "end_error", "conditional_gap")


def read(directory, variant):
    with (directory / f"{variant}.tsv").open() as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def passes(row):
    return (
        row["valid"] == "1"
        and float(row["endpoint"]) * int(row["side"]) > 0
        and (row["bounded"] == "0" or -0.125 <= float(row["state_z"]) <= 0.1875)
        and all(abs(float(row[key])) < 0.01 for key in ERRORS)
    )


def summarize(label, intervals):
    pairs = [pair for interval in intervals for pair in interval]
    traced = [new for _, new in pairs if new["hit"] == "1"]
    side_counts = [sum(passes(row) for row in ends) for ends in zip(*pairs)]
    whole_counts = [
        sum(all(passes(pair[variant]) for pair in interval) for interval in intervals)
        for variant in (0, 1)
    ]
    reported_side_counts = [
        sum(row["valid"] == "1" for row in ends) for ends in zip(*pairs)
    ]
    reported_whole_counts = [
        sum(interval[0][variant]["interval"] == "1" for interval in intervals)
        for variant in (0, 1)
    ]
    gained = sum(
        not passes(old) and passes(new) and new["hit"] == "1" for old, new in pairs
    )
    lost = sum(passes(old) and not passes(new) for old, new in pairs)
    gained_whole = sum(
        all(passes(new) for _, new in interval)
        and not all(passes(old) for old, _ in interval)
        and any(new["hit"] == "1" for _, new in interval)
        for interval in intervals
    )
    active_gains = sum(
        not passes(old)
        and passes(new)
        and new["hit"] == "1"
        and new["active_bound"] == "1"
        for old, new in pairs
    )
    calls = [
        sum(int(interval[0][variant]["actual_calls"]) for interval in intervals)
        for variant in (0, 1)
    ]
    print(f"{label} ({len(intervals):,} fits)")
    print(
        f"  Status sides {reported_side_counts[0]:,} -> {reported_side_counts[1]:,}, "
        f"intervals {reported_whole_counts[0]:,} -> {reported_whole_counts[1]:,}"
    )
    print(
        f"  Checked sides {side_counts[0]:,} -> {side_counts[1]:,}, "
        f"intervals {whole_counts[0]:,} -> {whole_counts[1]:,}"
    )
    print(
        f"  Traced sides {len(traced):,}, checked gains {gained:,} sides / {gained_whole:,} intervals, "
        f"side losses {lost:,}, gains with strictly active bound {active_gains:,}"
    )
    print(f"  Observed MINOS calls {calls[0]:,} -> {calls[1]:,}")
    if traced:
        for key in ERRORS:
            worst = max(abs(float(row[key])) for row in traced)
            print(f"  Worst traced {key}: {worst:.4g}")


def main(directory):
    base, patched, traced = (
        read(directory, variant) for variant in ("base", "hit", "trace")
    )
    if not len(base) == len(patched) == len(traced):
        raise SystemExit("Unequal sample sizes")
    groups = defaultdict(list)
    by_fit = defaultdict(list)
    invalid = 0
    for old, new, marker in zip(base, patched, traced):
        if (old["id"], old["side"]) != (new["id"], new["side"]):
            raise SystemExit("Baseline and patched trials differ")
        # Verify the trace build against the final patch, including call counts and states.
        new.pop("hit")
        hit = marker.pop("hit")
        if new != marker:
            raise SystemExit(
                f"Tracing changed the result for fit {new['id']}, side {new['side']}"
            )
        if old["side"] == "invalid-minimum":
            invalid += 1
            by_fit.setdefault(int(old["id"]), [])
            continue
        new["hit"] = hit
        by_fit[int(old["id"])].append((old, new))

    if set(by_fit) != set(range(1, 8101)):
        raise SystemExit("Missing fits from the grid")
    print(f"Eligible fits {len(by_fit) - invalid:,}, invalid fits {invalid:,}")
    intervals = []
    for interval in by_fit.values():
        if not interval:
            continue
        if [new["side"] for _, new in interval] != ["-1", "1"]:
            raise SystemExit("Fit is missing a side or has duplicate sides")
        for old, new in interval:
            independent = {"interval", "hit", "minos_calls", "actual_calls"}
            if new["hit"] == "0" and any(
                old[key] != new[key] for key in new.keys() - independent
            ):
                raise SystemExit(
                    f"Untraced side {new['side']} changed in fit {new['id']}"
                )
        representative = interval[0][1]
        groups[representative["bounded"], representative["displaced"]].append(interval)
        intervals.append(interval)

    for (bounded, displaced), group in sorted(groups.items()):
        bounds = "Box-constrained" if bounded == "1" else "Unconstrained"
        start = "displaced start" if displaced == "1" else "center start"
        summarize(f"{bounds}, {start}", group)
    summarize("All", intervals)

    for fit_id in (407, 6827):
        print(f"Witness {fit_id}")
        for old, new in by_fit[fit_id]:
            print(
                f"  Side {new['side']} validity {old['valid']} -> {new['valid']}, hit {new['hit']}, "
                f"endpoint {new['endpoint']} vs target {new['target']}, "
                f"nuisance {new['state_z']} vs target {new['target_z']}, "
                f"active bound {new['active_bound']}"
            )


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))
