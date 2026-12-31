# Programs behind the website

Run all commands from the top of the repository.

## Test the website

Start the site with `python3 -m http.server 8000 --bind 127.0.0.1 --directory docs`. In another terminal, with Node 24 or newer, run

```sh
node --test checks/minuit2-limits/math.test.mjs checks/profiles/illustrations.test.mjs checks/fit-cases.test.mjs checks/rounding.test.mjs
node checks/wasm/goofit/check.mjs
checks/minuit2-limits/replay.sh --check
```

The replay downloads the publisher’s ACWH archive and pinned upstream files. It requires Bash, curl, unzip, gzip, shasum, patch, gfortran, a C++17 compiler and rustc with edition 2024 support. Use `--write` to regenerate the historical table. The ACWH archive remains subject to the publisher’s licence.

For the end-to-end checks with the Python downloads enabled, run

```sh
cache="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/browser"
npm install --prefix "$cache" playwright-core@1.65.0
export NODE_PATH="$cache/node_modules"
node "$NODE_PATH/playwright-core/cli.js" install chromium
node checks/wasm/browser.cjs chromium
node checks/wasm/issues.cjs chromium
node checks/wasm/audit.cjs chromium
node checks/wasm/fit-cases.cjs chromium
node checks/wasm/rounding.cjs chromium
```

Substitute `webkit` or `firefox` in the install and test commands to run those engines. Set `BASE=https://christophdeil.com/minuit-checks/` to test the published site.

`python3 checks/links.py` checks all links between the files.

## What runs where

- **Live WebAssembly.** [ROOT C++](wasm/goofit), [minuit2-rs](wasm/rust) and [Fortran MINUIT](wasm/fortran) run locally in the browser. The Fortran build uses version 96.03 from CERNLIB via f2c. See [ROOT C++ source verification](https://christophdeil.com/minuit-checks/checks/#root-source). JavaScript plots each objective evaluation, including rejected trials. HESSE and MINOS exclude the initial MIGRAD calls.
- **Optional Python.** [iminuit 2.33.0](../docs/wasm/fit.py) runs from its PyPI wheel, including the code shown on the Limits page. [SciPy 1.18.0](../docs/wasm/bounds.py) shares the Pyodide runtime. Loading them contacts jsDelivr and PyPI. The separate [Basin](wasm/basin) comparison uses compiled Rust.
- **Illustrations.** The [flux plots](../docs/transforms/example.mjs) and [round-trip plots](../docs/limits/math.mjs) evaluate JavaScript formulas. The tables identify live conversions, live fits and [recorded native conversions](../docs/limits/native.json) separately. These include the [1975 ACWH deck](https://data.mendeley.com/datasets/9xhf4zk3vr/1), a precision experiment and a proposed C++ patch.
- **Verification.** At the default start the [checks](../docs/checks/compare.js) compare call counts and validity exactly, fitted quantities within 1e−10 absolute and limit conversions within 1e−10 relative. They recompute the objective at every call. Agreement can reproduce a bug. The bounded fits also show the error against the exact constrained solution. Solver stopping rules differ.

## Examples of single issues

[Recorded fits with ROOT](root/) · [History sources](history/) · [Architecture measurements](architecture/)

| Question | How to reproduce |
|---|---|
| Derivatives away from the minimum | [Run the Rust reference suite and one additional check against two C++ versions](parity/) |
| Bounded MINOS, covariance and contour levels | [Compare three Rust Python wheels and iminuit](bindings/) |
| Python calls, logging and contour algorithms | [Run the pybind11 probe](architecture/probe.md) |
| Wide limits and HESSE | [Build the ROOT baseline, narrow conversion and diagnostic step variants](minuit2-limits/hesse/) |
| Smoothing a bounded contour | [Reproduce the overshoot in iminuit](profiles/#can-smoothing-take-a-contour-outside-the-box) |
| Contours with a nuisance parameter | [Compare two ROOT C++ snapshots, minuit2-rs and the astronomy proposal](profiles/) |
| Sampling a radial velocity curve | [JavaScript with the 51 Peg b parameters](../docs/issues/numeric.mjs) and [input sources](https://christophdeil.com/minuit-checks/issues/#astronomy) |

## Rebuild the modules and reference data

Use Emscripten 6.0.0 on PATH, CMake, Ninja, Make, Rust 1.100.1 and wasm-bindgen-cli 0.2.130. Build scratch goes under `$MINUIT_CHECKS_DATA/tasks` (default `~/data/minuit-checks/tasks`). See the linked build directories for individual requirements and [licence notices](../docs/wasm/licenses).

```sh
rustup target add wasm32-unknown-unknown
checks/wasm/goofit/source.sh  # compare the standalone sources with ROOT tags
checks/wasm/goofit/build.sh
checks/wasm/goofit/check.sh --write
WRITE_FIXTURES=1 checks/wasm/rust/build.sh
WRITE_FIXTURES=1 checks/wasm/fortran/build.sh
checks/wasm/basin/build.sh
uv run --python 3.14 --with iminuit==2.33.0 --with numpy==2.4.6 python checks/trace.py
python3 checks/inventory.py
```

The inventory reads the pinned Git objects from `~/code/oss` when available. It needs Git with `clone --revision` to fetch missing snapshots. It counts the iminuit development snapshot separately from the released browser wheel.

## Where the work continues

| Question | Evidence and next step |
|---|---|
| Can an interior start move when a limit is far away? | [Replay the conversions](minuit2-limits/replay.sh) and [check HESSE separately](minuit2-limits/hesse/). Compare [iminuit #1106](https://github.com/scikit-hep/iminuit/issues/1106) with the two-sided proposal in [ROOT #24707](https://github.com/root-project/root/pull/24707). The one-sided changes landed in [ROOT #24613](https://github.com/root-project/root/pull/24613) and [Rust #58](https://github.com/machine-made/minuit2-rs/pull/58). |
| Do the reference workloads detect a missing curvature term? | [Compare two C++ versions with Rust](parity/). Offer a discriminating case for the [planned reference update](https://github.com/machine-made/minuit2-rs/pull/53#discussion_r4918895120). |
| Why does a stored Rust snapshot differ even when the C++ checks pass? | [Replay both reporting checks](parity/reports.sh). [Rust #67](https://github.com/machine-made/minuit2-rs/issues/67) covers schema and exact comparisons in the [baseline checker](https://github.com/machine-made/minuit2-rs/blob/bf6f3680fa36c62ff5e6a6198c731d9e69324828/scripts/check_rust_baseline.py). Keep this separate from [#69](https://github.com/machine-made/minuit2-rs/pull/69), which concerns where the differential reports can be written. |
| Can a Python fit evaluate outside a limit during MINOS? | [Build the wheels and trace every trial](bindings/). The bounded-interval fix is [Rust #59](https://github.com/machine-made/minuit2-rs/pull/59). The same script checks [#68](https://github.com/machine-made/minuit2-rs/pull/68) with a PyO3 consumer and tests covariance and contour levels independently. |
| Are the vertices on the requested profile contour? | [Measure the level error](profiles/) for the C++ unit circle and for a nuisance parameter in Rust. Review the search in [Rust #64](https://github.com/machine-made/minuit2-rs/pull/64) before proposing another. A C++ report can use the unbounded unit circle, separating the error from [limits](https://github.com/root-project/root/issues/13729). |
| Is the reported contour level invariant to a constant in the objective? | [Check two offsets through the Python API](bindings/). [Rust #61](https://github.com/machine-made/minuit2-rs/pull/61) fixed this in 0.7.1. The nuisance-parameter example above probes a different effect. |

For the C++ version history, [GooFit #11](https://github.com/GooFit/Minuit2/pull/11) updated the standalone mirror to ROOT 6.42.00. [iminuit #1215](https://github.com/scikit-hep/iminuit/pull/1215) adopted that snapshot. Subsequent changes to ROOT need a separate check against the version each package actually builds.
