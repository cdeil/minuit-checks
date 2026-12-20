"""Generate the native iminuit results for comparison with the browser wheel."""

import json
from pathlib import Path
from runpy import run_path

directory = Path(__file__).resolve().parents[1] / "docs" / "wasm"
driver = run_path(str(directory / "fit.py"))
start = [-2.7, 1.6]
fits = {}
for method in ("migrad", "simplex", "hesse", "minos"):
    fit = json.loads(driver["fit"](method, *start))
    fit["calls"] = len(fit["calls"])
    fits[method] = fit
report = {
    "start": start,
    "fits": fits,
    "roundTrips": [
        {"x": 1.5, "lower": 0, "upper": b, "value": driver["convert"](1.5, 0, b)}
        for b in (1e6, 1e9, 1e12)
    ],
}
(directory / "iminuit-native.json").write_text(json.dumps(report, indent=2) + "\n")
