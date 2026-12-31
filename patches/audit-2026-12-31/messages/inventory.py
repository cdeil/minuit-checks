"""Map current MnPrint warnings and errors to the prior inventory and sweep logs."""

import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path


OLD = (
    Path(__file__).resolve().parents[2]
    / "audit-2026-12-30"
    / "probes"
    / "minuit2-messages.json"
)
CALL = re.compile(r'^\s*print\.(Warn|Error)\s*\(\s*("(?:[^"\\]|\\.)*"|\w+)', re.M)
PREFIX = re.compile(r'MnPrint print\("([^"]+)"')


def words(text):
    return " ".join(text.split())


def previous():
    entries = json.loads(OLD.read_text())
    previous_by_message = {}
    for entry in entries:
        path, line = entry["site"].split()[0].rsplit(":", 1)
        message = entry["message"].split("] ", 1)[1]
        argument = re.match(r'^("(?:[^"\\]|\\.)*"|\w+)', message)[1]
        key = path, entry["level"], words(argument)
        previous_by_message.setdefault(key, []).append(line)
    return previous_by_message


def scan(source):
    sites = []
    package = source / "math" / "minuit2"
    for folder in ("src", "inc"):
        for path in sorted((package / folder).rglob("*")):
            if path.suffix not in {".h", ".cxx"}:
                continue
            code = path.read_text()
            for match in CALL.finditer(code):
                prefix = PREFIX.findall(code[:match.start()])[-1]
                site = path.relative_to(package).as_posix()
                line = code.count("\n", 0, match.start(1)) + 1
                level, argument = match.groups()
                context = "default"
                if path.name == "MnSeedGenerator.cxx" and line > code[:code.index("#if 0")].count("\n"):
                    context = "disabled source"
                if path.name == "MnLineSearch.cxx":
                    context = "optional line search"
                if path.name == "GradientCalculator.cxx":
                    context = "no OpenMP"
                sites.append((site, line, level.lower(), prefix, words(argument), context))
    return sorted(sites)


def captured(directory):
    if directory is None:
        return Counter()
    seen = Counter()
    for round_number in (1, 2):
        for record in (directory / f"base-{round_number}-1.log").read_text().splitlines():
            _, _, severity, message = record.split("\t", 3)
            seen[("error" if severity == "0" else "warn", words(message))] += 1
    return seen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root_source", type=Path)
    parser.add_argument("--logs", type=Path)
    args = parser.parse_args()
    prior = previous()
    seen = captured(args.logs)
    sites = scan(args.root_source)
    keys = Counter((level, prefix, arg) for _, _, level, prefix, arg, _ in sites)
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
    writer.writerow(("file", "line", "level", "prefix", "first argument", "source context", "old line", "hits"))
    matched_messages = set()
    for path, line, level, prefix, argument, context in sites:
        search = f"{prefix} {argument[1:-1].strip()}"
        matches = [
            (severity, message) for severity, message in seen
            if severity == level and (message == search or message.startswith(search + " "))
        ]
        matched_messages.update(matches)
        count = sum(seen[key] for key in matches)
        hits = str(count) if args.logs else "-"
        if count and keys[level, prefix, argument] > 1:
            hits += " shared"
        old = prior.get((path, level, argument), [])
        writer.writerow((path, line, level, prefix, argument, context, old.pop(0) if old else "-", hits))

    print("Current sites:", len(sites), Counter(row[2] for row in sites), file=sys.stderr)
    print("Old sites without a match:", {key: lines for key, lines in prior.items() if lines}, file=sys.stderr)
    print("Captured messages without a matching site:", sum(seen[key] for key in seen.keys() - matched_messages),
          file=sys.stderr)


if __name__ == "__main__":
    main()
