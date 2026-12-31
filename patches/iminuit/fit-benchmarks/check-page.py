"""Verify the rendered benchmark page against the captured measurements."""

import argparse
import csv
from pathlib import Path
from urllib.parse import unquote, urlsplit

from bs4 import BeautifulSoup


def read_csv(name):
    with Path(__file__).with_name(name).open(newline="") as stream:
        return list(csv.DictReader(stream))


def number(text):
    return float(text.replace(",", ""))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    args = parser.parse_args()
    soup = BeautifulSoup(args.html.read_bytes(), "html.parser")
    tables = [
        [
            [cell.get_text(strip=True) for cell in row("td")]
            for row in table.select("tbody tr")
        ]
        for table in soup("table")
    ]
    fits, roofit, optimizers = tables
    cost = {
        row["benchmark"]: float(row["median_ms"]) for row in read_csv("cost-macos.csv")
    }
    assert [number(row[0]) for row in fits] == [10, 1_000, 100_000, 1_000_000]
    for size, *times in fits:
        n = int(number(size))
        names = (
            f"test_minuit_UnbinnedNLL[False-{n}]",
            f"test_minuit[True-False-{n}]",
            f"test_minuit_cfunc[{n}]",
            f"test_minuit_parallel_fastmath[False-{n}]",
        )
        assert [number(time) for time in times] == [
            float(f"{cost[name]:.3g}") for name in names
        ]

    text = " ".join(soup.get_text().split())
    for lib in ("scipy.stats", "numba_stats"):
        assert f"{1000 * cost[f'test_nll[{lib}-10]']:.3g} µs" in text
        assert f"{cost[f'test_nll[{lib}-1000000]']:.3g} ms" in text
    overhead = cost["test_minuit_UnbinnedNLL[False-10]"] - cost["test_minuit_cfunc[10]"]
    assert f"saved about {overhead:.2f} ms" in text

    matched = read_csv("roofit-macos.csv")
    assert [int(number(row[0])) for row in roofit] == [1_000, 100_000, 1_000_000]
    assert [number(time) for _, *times in roofit for time in times] == [
        float(f"{float(row['median_ms']):.3g}") for row in matched
    ]
    assert (
        "within a billionth of a standard error and uncertainties within 0.0003%"
        in text
    )
    for name in (
        "roofit-macos.csv",
        "roofit-linux.csv",
        "roofit-repeat-macos.csv",
        "roofit-repeat-linux.csv",
    ):
        for row in read_csv(name):
            assert row["repeats"] == "7"
            assert float(row["max_delta_sigma"]) < 1e-9
            assert float(row["max_rel_error_diff"]) < 3e-6

    optimizer_data = read_csv("optimizers-macos.csv")
    methods = [row["method"] for row in optimizer_data if row["parameters"] == "2"]
    for method, (label, *cells) in zip(methods, optimizers, strict=True):
        family, solver = label.split(maxsplit=1)
        solver = solver.removesuffix(" (default)")
        assert method == (f"LN_{solver}" if family == "NLopt" else solver)
        data = [row for row in optimizer_data if row["method"] == method]
        assert [row["parameters"] for row in data] == ["2", "10", "100"]
        assert cells == [
            f"{row['calls_per_parameter']} / {row['max_deviation']}" for row in data
        ]
        success = (16, 2, 0) if method == "Nelder-Mead" else (16, 16, 16)
        assert tuple(int(row["converged"]) for row in data) == success

    for link in soup.select("a.reference.internal[href], a.reference.download[href]"):
        path = unquote(urlsplit(link["href"]).path)
        if path:
            assert (args.html.parent / path).exists(), link["href"]
    print("Verified benchmark tables, measured values and local links.")


if __name__ == "__main__":
    main()
