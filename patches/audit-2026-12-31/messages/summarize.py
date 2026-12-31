"""Compare complete result rows and classify the emitted diagnostics."""

import sys
from collections import Counter, defaultdict
from pathlib import Path


TARGETS = ("No improvement in line search", "Analytical calculator")


def read_messages(path):
    messages = defaultdict(list)
    for line in path.read_text().splitlines():
        phase, index, level, message = line.split("\t", 3)
        messages[phase, index].append((int(level), message))
    return messages


def summarize(directory, round_number, variant, changed):
    def artifact(variant, level, extension):
        return directory / f"{variant}-{round_number}-{level}.{extension}"

    result = artifact("base", 1, "tsv").read_bytes()
    base = read_messages(artifact("base", 1, "log"))
    candidate = read_messages(artifact(variant, 1, "log"))
    baseline_debug = read_messages(artifact("base", 3, "log"))
    candidate_debug = read_messages(artifact(variant, 3, "log"))

    for name in ("base", variant):
        for level in (1, 3):
            assert result == artifact(name, level, "tsv").read_bytes()

    def is_target(text):
        return any(target in text for target in changed)

    for key in base.keys() | candidate.keys() | baseline_debug.keys() | candidate_debug.keys():
        assert candidate[key] == [(lev, msg) for lev, msg in base[key] if not is_target(msg)]
        assert candidate_debug[key] == [
            (3 if is_target(msg) else lev, msg) for lev, msg in baseline_debug[key]
        ]

    counts = Counter()
    targets = Counter()
    for line in result.decode().splitlines():
        phase, index, valid, *data = line.split("\t")
        key = phase, index
        outcome = phase, bool(int(valid))
        counts[outcome + (bool(base[key]), bool(candidate[key]))] += 1
        for target in TARGETS:
            if any(target in message for _, message in base[key]):
                targets[outcome + (target,)] += 1
                if phase == "MIGRAD" and valid == "1" and float(data[4]) > .002 and not candidate[key]:
                    print("silent valid MIGRAD, excess > .002", index, target, data[4])
        if phase == "CONTOUR" and valid == "0" and base[key] and not candidate[key]:
            print("newly silent incomplete contour", index, "points", data[0])

    for phase in ("MIGRAD", "HESSE", "MINOS", "CONTOUR"):
        for valid in (True, False):
            outcome = phase, valid
            before, after = sum(counts[outcome + (True, c)] for c in (True, False)), counts[outcome + (True, True)]
            total = sum(counts[outcome + (b, c)] for b in (True, False) for c in (True, False))
            print(phase, "valid" if valid else "invalid/incomplete", total, before, after,
                  *(targets[outcome + (target,)] for target in TARGETS))


if __name__ == "__main__":
    for variant, changed in (
        ("hesse-gradient-debug", (TARGETS[1],)),
        ("migrad-line-search-debug", (TARGETS[0],)),
        ("fit-diagnostics", TARGETS),
    ):
        for round_number in (1, 2, 3):
            print(variant, "round", round_number)
            summarize(Path(sys.argv[1]), round_number, variant, changed)
