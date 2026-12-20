# Incomplete and out-of-bounds contours

Two independent proposals for [iminuit develop at e030ff1](https://github.com/scikit-hep/iminuit/blob/e030ff15a06f50a7f15a3da3422aaa91869c427e/src/iminuit/minuit.py#L2254-L2275), with its pinned [Minuit2 at 035820a](https://github.com/GooFit/Minuit2/blob/035820a70b41c3e29dafa1ea564b884b56ef0599/src/MnContours.cxx#L332-L341). [#761](https://github.com/scikit-hep/iminuit/pull/761) closed contours for plotting and [#764](https://github.com/scikit-hep/iminuit/pull/764) added smoothing. [#1160](https://github.com/scikit-hep/iminuit/pull/1160) corrected per-axis limits inside the experimental search. These proposals address the shared Python code after the search.

[Explore the example](https://christophdeil.com/minuit-checks/issues/#smoothing) or [reproduce the baseline](../../../checks/profiles/README.md#can-smoothing-take-a-contour-outside-the-box). For x² + y² = 1 inside [−b, b]², request 16 vertices and 201 samples.

| b | Unpatched | Proposed |
|---:|---|---|
| 0.25 | Four side midpoints become 201 samples despite no level crossing | Warn and return the four original points |
| 0.75 | All vertices feasible, 114 samples outside, peak 0.81943 | Warn and return 201 linear samples, peak 0.75 |
| 1.50 | Feasible cubic, worst radial error 0.000064 | Unchanged |

1. [Report incomplete contours](01-incomplete.patch). When fewer than `size` points arrive, emit `IMinuitWarning` with the counts and return an open (N, 2) array, including (0, 2) on failure. `draw_mncontour` raises because Matplotlib would force closure. `draw_mnmatrix` shows available points as markers. A full count alone cannot establish that the contour is accurate.
2. [Respect bounds during interpolation](02-bounded-interpolation.patch). Check the returned spline samples against the two selected parameters’ limits. On overshoot, interpolate both coordinates along the original segments. A segment between feasible vertices stays inside the box. Clipping can introduce artificial runs along a limit. Always using segments raises the error at b = 1.5 to 0.019. Reject interpolation of already infeasible vertices. The check covers the returned samples only and does no extra fits.

## Reproduce

From the minuit-checks root, run with Bash, Git, curl, uv and a C++ compiler. Either patch also applies alone.

```sh
set -euo pipefail
patches="$PWD/patches/iminuit/contours"
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/contours.XXXXXXXX")
trap 'rm -r "$work"' EXIT
rev=e030ff15a06f50a7f15a3da3422aaa91869c427e
core=035820a70b41c3e29dafa1ea564b884b56ef0599
mkdir "$work/src"
curl -fsSL "https://codeload.github.com/scikit-hep/iminuit/tar.gz/$rev" |
    tar xzf - -C "$work/src" --strip-components=1
mkdir -p "$work/src/extern/Minuit2"
curl -fsSL "https://codeload.github.com/GooFit/Minuit2/tar.gz/$core" |
    tar xzf - -C "$work/src/extern/Minuit2" --strip-components=1
(
    cd "$work/src"
    git apply --check "$patches"/*.patch
    git apply "$patches"/*.patch
    uv venv --python 3.14 "$work/env"
    . "$work/env/bin/activate"
    uv pip install . pytest numpy==2.4.6 scipy==1.18.0 matplotlib==3.11.2 \
        annotated-types jacobi tabulate ipython
    export MPLBACKEND=Agg MPLCONFIGDIR="$work/mpl"
    python -m pytest -o addopts="" -q tests/test_{minuit,draw,without_scipy,issue}.py \
        -k 'mncontour or incomplete_contour or mnmatrix'
    python -m pytest -o addopts="" -q -rs
)
```

With the new tests and original code, six cases failed and the feasible cubic control passed. With both patches, all 55 focused tests passed on macOS arm64 and Linux x86-64. The full runs passed 911 and 912 tests respectively, with 14 and 13 skips for optional dependencies and platform support.
