# MINUIT Checks

[Run MINUIT in your browser](https://christophdeil.com/minuit-checks/). The four engines evaluate the same function. Change the start, choose an engine and step through its calls.

| Page | Question |
|---|---|
| [Algorithms](https://christophdeil.com/minuit-checks/) | How do MIGRAD and SIMPLEX search? What do HESSE and MINOS measure after MIGRAD? |
| [Learn](https://christophdeil.com/minuit-checks/learn/) | What are G2, EDM, dcovar and the variable metric builder? How do the state objects and flags of Minuit2 and iminuit fit together? |
| [Code](https://christophdeil.com/minuit-checks/code/) | How large are the implementations and test suites? Where does each algorithm live? |
| [Limits](https://christophdeil.com/minuit-checks/transforms/) | How does a flux limit in iminuit become a sine or square root inside MIGRAD? |
| [Precision](https://christophdeil.com/minuit-checks/transforms/precision.html) | Can a better formula in ordinary double precision beat extra bits? Try the live C++ calculation. |
| [Alternatives](https://christophdeil.com/minuit-checks/transforms/maps.html) | Could a parabola, sigmoid or bound-aware solver replace the sine? |
| [Scaling](https://christophdeil.com/minuit-checks/scaling/) | What does Gammapy send to iminuit when a flux is tiny? |
| [Architecture](https://christophdeil.com/minuit-checks/architecture/) | Which C++ components reach a fit? How does Python call them? What could be simpler? |
| [History](https://christophdeil.com/minuit-checks/history/) | Who changed which components? Which requests recur? |
| [Numerical checks](https://christophdeil.com/minuit-checks/limits/) | Why does 1.5 become 953.67? Was the guard already in Fortran? |
| [Bounded fits](https://christophdeil.com/minuit-checks/limits/#compare) | Where do MIGRAD, Basin and SciPy first evaluate the function? How far from the exact solution do they stop? |
| [Checks](https://christophdeil.com/minuit-checks/checks/) | Does each browser build agree with its own native reference? |
| [Fit recovery](https://christophdeil.com/minuit-checks/fit-cases/) | Which of 449 fits need a different start, a gradient or more calls? |
| [Rounding and MINOS](https://christophdeil.com/minuit-checks/fit-cases/rounding.html) | How can two costs have distinct minima and give the same answer to every float32 call? |
| [Benchmarks](https://christophdeil.com/minuit-checks/checks/#benchmarks) | How much faster is an unbinned fit after removing the sort? |
| [Issues](https://christophdeil.com/minuit-checks/issues/) | Which contour points miss the target? How can the 51 Peg b plot disagree with a good fit? |
| [HESSE probes](https://christophdeil.com/minuit-checks/limits/#hesse) | Why can HESSE return to the correct minimum and still underestimate the error? |
| [Reading](https://christophdeil.com/minuit-checks/reading/) | Which papers, manuals and issues explain the results? |

[Review proposed upstream patches and run their regression cases](patches/)

[Review of the Minuit2 interface and of state handling](minuit2-review/report.md): what iminuit works around, new defects with reproducers, and proposals for small upstream changes.

## What runs where

- **Live WebAssembly.** [ROOT C++](checks/wasm/goofit), [minuit2-rs](checks/wasm/rust) and [Fortran MINUIT](checks/wasm/fortran) run locally in the browser. The Fortran build uses version 96.03 from CERNLIB via f2c. See [ROOT C++ source verification](https://christophdeil.com/minuit-checks/checks/#root-source). JavaScript plots each objective evaluation, including rejected trials. HESSE and MINOS exclude the initial MIGRAD calls.
- **Optional Python.** [iminuit 2.33.0](docs/wasm/fit.py) runs from its PyPI wheel, including the code shown on the Limits page. [SciPy 1.18.0](docs/wasm/bounds.py) shares the Pyodide runtime. Loading them contacts jsDelivr and PyPI. The separate [Basin](checks/wasm/basin) comparison uses compiled Rust.
- **Illustrations.** The [flux plots](docs/transforms/example.mjs) and [round-trip plots](docs/limits/math.mjs) evaluate JavaScript formulas. The tables identify live conversions, live fits and [recorded native conversions](docs/limits/native.json) separately. These include the [1975 ACWH deck](https://data.mendeley.com/datasets/9xhf4zk3vr/1), a precision experiment and a proposed C++ patch.
- **Verification.** At the default start the [checks](docs/checks/compare.js) compare call counts and validity exactly, fitted quantities within 1e−10 absolute and limit conversions within 1e−10 relative. They recompute the objective at every call. Agreement can reproduce a bug. The bounded fits also show the error against the exact constrained solution. Solver stopping rules differ.

## Reproduce the checks

GitHub Pages serves `docs/` from `main`. To [open the site locally](http://127.0.0.1:8000/), run

```sh
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
```

In another terminal, with Node 24 or newer, run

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

### Standalone issue examples

[Follow-ups and public upstream discussions](checks/README.md) · [History sources](checks/history/) · [Architecture measurements](checks/architecture/)

| Question | How to reproduce |
|---|---|
| Derivatives away from the minimum | [Run the Rust reference suite and one additional check against two C++ versions](checks/parity/) |
| Bounded MINOS, covariance and contour levels | [Compare three Rust Python wheels and iminuit](checks/bindings/) |
| Python calls, logging and contour algorithms | [Run the pybind11 probe](checks/architecture/probe.md) |
| Wide limits and HESSE | [Build the ROOT baseline, narrow conversion and diagnostic step variants](checks/minuit2-limits/hesse/) |
| Smoothing a bounded contour | [Reproduce the overshoot in iminuit](checks/profiles/#can-smoothing-take-a-contour-outside-the-box) |
| Contours with a nuisance parameter | [Compare two ROOT C++ snapshots, minuit2-rs and the astronomy proposal](checks/profiles/) |
| Sampling a radial velocity curve | [JavaScript with the 51 Peg b parameters](docs/issues/numeric.mjs) and [input sources](https://christophdeil.com/minuit-checks/issues/#astronomy) |
| Lazy import timings and public API | [Compare the parent, initializer-only variant and proposed Python changes](checks/imports/) |

### Rebuild the modules and reference data

Use Emscripten 6.0.0 on PATH, CMake, Ninja, Make, Rust 1.100.1 and wasm-bindgen-cli 0.2.130. Build scratch goes under `$MINUIT_CHECKS_DATA/tasks` (default `~/data/minuit-checks/tasks`). See the linked build directories for individual requirements and [licence notices](docs/wasm/licenses).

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

## iminuit working notes

These independent review notes are snapshots from December 2026. See the [current pull requests](https://github.com/scikit-hep/iminuit/pulls)
and [issues](https://github.com/scikit-hep/iminuit/issues) for live status.

| Document | Content |
|---|---|
| [Ready contributions](ready.md) | Submission order, single-topic branches, test results and changes to hold |
| [overview.md](overview.md) | Every open pull request and issue: date, assessment, next step |
| [next.md](next.md) | Handover: all prepared work, its state and the suggested order |
| [Fit cases](fit-cases/) | Small reproducible problems with independent targets, objective and gradient counts, and comparisons across restart policies |
| [Agent skill](skills/) | Fit and diagnose models with iminuit and Minuit2. Includes examples and two blind trials of the guidance |
| [iminuit audit](iminuit-audit.md) | Confirmed defects, proposed changes, experiments and validation scripts |
| [ports.md](ports.md) | Other implementations of MINUIT: ports, rewrites and wrappers in other languages |
| [ideas.md](ideas.md) | Problems found, workarounds that can go, missing tests, developer setup, type checking, CI. Starts with a plan of 30 small pull requests |
| [maintainer-intro.md](maintainer-intro.md) | iminuit in five minutes: architecture, build, CI, release |
| [benchmarks.md](benchmarks.md) | The numbers of the benchmark page, measured again |
| [summation.md](summation.md) | How precise the sums in the cost functions are, and what other projects do |
| [slots-downstream.md](slots-downstream.md) | Would four cost functions without an instance `__dict__` break users? A check of 245 repositories |
| [module-hiding.md](module-hiding.md) | Why the tests hide modules, whether that can go, and a simpler way |
| [minuit2-limits.md](minuit2-limits.md) | The Minuit2 limits fix: why the ROOT tests fail with it and which way to go |
| [code-notes.md](code-notes.md) | Seventeen questions from reading the code, each with an answer |
| [checks/](checks), [data/](data) | Scripts and timings behind the statements |
