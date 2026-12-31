import os
import statistics
import sys
from pathlib import Path

from analyze import cohort, rows

SOURCE = Path(os.environ["BASIN_REFERENCE"])


def calls(path):
    out = {}
    for line in path.open():
        fields = line.split()
        if fields[0] == "id":
            key = int(fields[1])
        elif fields[0] == "result":
            _, direction, parameter, n, _valid = fields
            assert parameter == "0"
            out[key, "hi" if direction == "1" else "lo"] = int(n)
    return out


def main():
    targeted = {
        (int(a["id"]), side)
        for a, b, c in rows(SOURCE)
        for side in ("hi", "lo")
        if cohort(a, b, c, side) == "bad_double"
    }
    for mode in sys.argv[1:]:
        data = calls(
            Path(os.getenv("BASIN_TRACE_DIRECTORY", ".")) / f"cost-{mode}.trace"
        )
        values = [data[k] for k in targeted]
        print(mode, len(values), sum(values), statistics.median(values), max(values))


if __name__ == "__main__":
    main()
