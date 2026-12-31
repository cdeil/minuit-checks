# Reproducing the iminuit benchmark refresh

> **Correction, 31 December.** A review found two problems in this refresh. The "Numba" column of the MIGRAD-only table timed `test_minuit[True-False-n]`, the log-density cost without outer compilation; the compiled cost is `[False-True-n]` (0.127 ms at 10 events, not 0.288 ms). The same error is in `cost-macos.csv`, `cost-linux.csv`, `run.sh` and `check-page.py`. The refresh was also measured on a busy machine, and repeats on a less loaded one reproduce the December 20 and 21 timings below. Use those until this section is remeasured. The agreement of fitted values holds to a millionth of a standard error, not a billionth.

The [public benchmark notes](../../../benchmarks.md#december-31-refresh)
summarize the results. The [documentation patch](fit-benchmarks.patch)
includes the optimizer script and applies to
[`27c13b6`](https://github.com/scikit-hep/iminuit/commit/27c13b6c2b423f9a4d95aea8b5807d4b6173a768).
The patch changes the README, benchmark page and optimizer script. Both
measurement builds used this base and the Minuit2 gitlink
`035820a70b41c3e29dafa1ea564b884b56ef0599` (tag `v6-42-00`).

## Run

Use an iminuit source directory at the revision above with its submodule
initialized, and a fresh benchmark environment. Set `IMINUIT_SOURCE` to
the absolute path to that directory. Run these commands from the root of
the notes repository.

```bash
NOTES=$PWD
PATCHES="$NOTES/patches/iminuit/fit-benchmarks"
git -C "$IMINUIT_SOURCE" submodule update --init --recursive
git -C "$IMINUIT_SOURCE" apply "$PATCHES/fit-benchmarks.patch"
BENCH_ENV="$PWD/.venv-benchmarks"
uv venv --python 3.14 "$BENCH_ENV"
uv pip install --python "$BENCH_ENV/bin/python" "$IMINUIT_SOURCE" \
    numpy==2.5.5 numba==0.68.1 numba-stats==1.14.0 scipy==1.18.1 \
    pytest==9.2.0 pytest-benchmark==5.3.1 nlopt==2.11.0 root==6.42.2a1
bash "$PATCHES/run.sh" "$BENCH_ENV/bin/python" "$IMINUIT_SOURCE" "$PWD/benchmark-results"
```

The matched benchmark uses the [same-data RooFit script](../../../checks/roofit.py).
The test runner takes several minutes, including the 100-parameter NLopt
comparison. It produces CSVs and the full pytest-benchmark JSON, which
may include environment metadata. The published CSVs record the timing
statistics and omit machine-specific metadata.

| Platform | Processor | CPython | C++ compiler, Release build |
|---|---|---|---|
| macOS arm64 | Apple M5 Pro | 3.14.10 | Apple Clang 21.0.0 |
| Linux x86-64 | Intel Core i5-14600K | 3.14.8 | GCC 16.2.1 |

Both use RooFit from the ROOT 6.42.02 pre-release wheel. On Linux the
wheel's interpreter reported an include-path diagnostic involving
`manylinux-gcc-wrapper`. The precompiled CPU backend completed every
likelihood and fit check.

## What was measured

- **MIGRAD-only fit timing.** The script selects the 16 fit benchmarks
  for four sample sizes and four modes, and four separate cost calls for
  the two density implementations at ten and one million events. The
  fits reset the same Minuit instance and run MIGRAD. The model uses a
  Gaussian signal and truncated exponential background. The sample and
  cost configuration come from the pinned `bench/test_cost.py`.
  [macOS timings](cost-macos.csv), [Linux timings](cost-linux.csv).
- **Agreement for the MIGRAD-only fits.** A separate untimed run
  exercises the actual benchmark callables. It checks the SciPy and
  Numba density costs, compares all parameters and uncertainties, and
  records accuracy and the objective in common units. The function call
  counts were 142, 78, 82 and 86 at 10, 1,000, 100,000 and one million
  events, respectively, in every configuration. The largest relative
  uncertainty difference was `4.03e-7`. All 32 fits reported accurate
  covariance. [macOS agreement](agreement-macos.csv), [Linux agreement](agreement-linux.csv).
- **Matched RooFit timing.** All three paths use the same seeded draws
  and fit the same Gaussian and exponential truncated and normalized on
  [0, 1]. Each fit starts from the same values and step sizes with the
  same limits, strategy 1 and tolerance 0.1. The script compares the
  negative log-likelihood at two points before fitting. Data conversion,
  JIT compilation and warm-up are excluded. The timed interval includes
  minimizer construction, MIGRAD, HESSE and reading the result. The
  median is taken over seven repeats with rotating method order.
  [macOS timings](roofit-macos.csv), [Linux timings](roofit-linux.csv).
- **Timing sensitivity.** The machines were shared during measurements.
  At 100,000 events in the macOS repeat, RooFit and parallel Numba took
  136 and 149 ms, compared with 117 and 87.9 ms in the first run. The
  million-event ordering held in the repeat on both systems, while
  single-threaded RooFit's million-event median ranged from 1.39 to
  1.62 s on macOS and from 1.59 to 2.78 s on Linux. All repeat fits
  converged with accurate covariance and uncertainties matched within
  0.0003%. [macOS repeat](roofit-repeat-macos.csv), [Linux repeat](roofit-repeat-linux.csv).
- **Optimizer comparison.** 12 configurations each fit the same
  16 targets at each of 3 dimensions. The solver's own stopping criteria
  apply, with an explicit 500 evaluations per parameter cap on NLopt.
  All NLopt fits converged with the cap. The Linux output matched the
  uncapped run at the precision of the printed medians. Nelder–Mead
  reported success in 16, 2 and 0 of 16 fits for 2, 10 and 100 parameters
  on both systems. Every other configuration reported 16 successes at
  every dimension on both systems. [macOS comparison](optimizers-macos.csv),
  [Linux comparison](optimizers-linux.csv).

The two unbinned experiments use separate samples and timing intervals.
The benchmark covers only RooFit's CPU backend on one thread. The optimization
example is separable and uses different stopping criteria across solvers.

## Documentation and tests

The base and patched source passed the same test suite with NumPy 2.5.5
and JAX on both platforms. On macOS 1,056 tests passed and the
`float128` test was skipped because the type is unavailable. On Linux
all 1,057 tests passed. The full pre-commit hook run passed.
With the old plot script evaluated in a single process, the first MIGRAD
result raised `AttributeError` on the removed `Minuit.np_values()` call.
The updated optimizer script produced all 36 rows on both platforms.
Repeating it from the patched source reproduced both recorded CSVs
byte-for-byte.

The Sphinx build with notebook execution enabled and warnings treated as
errors passed with CPython 3.11.15 and Sphinx 9.0.4. The rendered page
was checked against the CSVs, including its three tables, quoted
cost-evaluation times, matched-fit agreement bounds and the local links.

```bash
cd "$IMINUIT_SOURCE"
JUPYTER_PLATFORM_DIRS=1 uvx nox -s doc
.nox/doc/bin/python "$PATCHES/check-page.py" build/html/benchmark.html
```
