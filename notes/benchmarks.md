# iminuit benchmarks

## December 31 refresh

> **Correction, 31 December.** A review found two problems in this refresh. The "Numba" column of the MIGRAD-only table timed `test_minuit[True-False-n]`, the log-density cost without outer compilation; the compiled cost is `[False-True-n]` (0.127 ms at 10 events, not 0.288 ms). The same error is in `cost-macos.csv`, `cost-linux.csv`, `run.sh` and `check-page.py`. The refresh was also measured on a busy machine, and repeats on a less loaded one reproduce the December 20 and 21 timings below. Use those until this section is remeasured. The agreement of fitted values holds to a millionth of a standard error, not a billionth.

The comparison uses iminuit [`27c13b6`](https://github.com/scikit-hep/iminuit/commit/27c13b6c2b423f9a4d95aea8b5807d4b6173a768)
with bundled Minuit2 6.42.00. For the matched, unbinned fit, single-threaded
RooFit was faster than `UnbinnedNLL` at each sample size on both machines.
The six-thread Numba cost led at one million events and came last at
1,000 events. The 100,000-event ranking changed between macOS runs.

Median milliseconds for the matched fit, including MIGRAD and HESSE.

| Machine | Events | RooFit CPU | iminuit UnbinnedNLL | iminuit Numba × 6 |
|---|---:|---:|---:|---:|
| macOS | 1,000 | 1.30 | 1.88 | 17.5 |
| macOS | 100,000 | 117 | 197 | 87.9 |
| macOS | 1,000,000 | 1,390 | 2,390 | 712 |
| Linux | 1,000 | 1.29 | 1.70 | 8.68 |
| Linux | 100,000 | 105 | 163 | 44.8 |
| Linux | 1,000,000 | 1,590 | 3,140 | 747 |

Across the 126 timed fits in the table the largest differences from RooFit were
`6.60e-10` of a standard error for fitted values and `2.35e-6` relative
for errors (0.000235%). These are comparisons of specific cost
implementations and interfaces to Minuit2. Parallel RooFit was outside
the benchmark.

In the separate MIGRAD-only benchmarks, all 20 cases passed on each
machine. An untimed recheck found identical function call counts across
the four implementations and accurate covariance in all 32 fits. The
largest fitted-parameter difference was `8.98e-7` of a standard error,
including the background slope.

See the [reproduction commands, patch and CSVs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/iminuit/fit-benchmarks)
for both timing studies, their scope and the solver comparison.

## RooFit and iminuit

**Which is faster on the same data?** For this model, RooFit’s CPU backend
wins the single-thread comparison. The six-thread Numba cost is faster
at 100,000 and one million events, but slower at 1,000. We did not test
parallel RooFit. These timings include the cost implementations and the
two interfaces to Minuit2.

Median milliseconds per fit, including MIGRAD and HESSE, measured on 2026-12-21.

| Machine | Events | RooFit CPU | iminuit UnbinnedNLL | iminuit Numba × 6 |
|---|---:|---:|---:|---:|
| Mac | 1,000 | 0.698 | 1.05 | 16.1 |
| Mac | 100,000 | 77.6 | 139 | 46.4 |
| Mac | 1,000,000 | 877 | 1,614 | 326 |
| Linux | 1,000 | 1.08 | 1.53 | 7.88 |
| Linux | 100,000 | 101 | 157 | 40 |
| Linux | 1,000,000 | 1,194 | 1,814 | 372 |

* **Model.** A seeded, shuffled sample with equal numbers of Gaussian and
  exponential events in [0, 1]. Both densities are normalized over this interval.
  Fit the signal fraction, mean, width and exponential slope. The single-thread
  iminuit fit uses `UnbinnedNLL` with a Numba-compiled density. The parallel
  version computes the negative log-likelihood directly with fast math.
* **Timing.** Reuse the data and likelihood, reset the same starting values,
  steps and limits, construct a minimizer, run MIGRAD and HESSE, and read the
  results. Strategy 1, tolerance 0.1. Rotate the order over seven repeats
  after warm-up. Exclude data conversion and JIT compilation. The sorting
  comparison below uses a different model and omits the explicit HESSE call.
* **Agreement.** Check the negative log-likelihood at two points before fitting.
  Require convergence and an accurate covariance on every fit. Across both
  machines the parameter differences were below 10⁻⁸ of a RooFit standard
  error. The largest relative difference in reported errors was under 0.0003%.
* **Versions.** [iminuit e030ff1](https://github.com/scikit-hep/iminuit/tree/e030ff15a06f50a7f15a3da3422aaa91869c427e)
  bundles Minuit2 6.42.00. RooFit uses ROOT 6.42.02 from the alpha PyPI
  distribution. Apple M5 Pro on macOS with Python 3.14.10 and Intel Core
  i5-14600K on Linux with Python 3.14.8.

[Script](../checks/roofit.py) · [Quartiles, medians and fit agreement](../data/roofit-2026-12-21.csv)

Run from this repository, with `IMINUIT` pointing to a checkout of the
revision above with its Minuit2 submodule initialized.

```bash
uv venv --python 3.14
uv pip install "$IMINUIT" numpy==2.5.5 numba==0.68.1 numba-stats==1.14.0 scipy==1.18.1 root==6.42.2a1
NUMBA_NUM_THREADS=6 OPENBLAS_NUM_THREADS=1 .venv/bin/python checks/roofit.py
```

The script writes `roofit.csv` in the working directory.

## After the sorting fix · 2026-12-20

Median time in milliseconds for a four-parameter unbinned fit, including
`m.reset()` and `m.migrad()`. We ran the same
[benchmark](https://github.com/scikit-hep/iminuit/blob/e030ff15a06f50a7f15a3da3422aaa91869c427e/bench/test_cost.py)
on the [parent of #1175](https://github.com/scikit-hep/iminuit/commit/7175ac9a103eca5f3032bfdf5340d7259564ba2d)
and [develop](https://github.com/scikit-hep/iminuit/commit/e030ff15a06f50a7f15a3da3422aaa91869c427e).
Both use ROOT Minuit2 6.42.00. The snapshots include other changes as well.

| Events | Mac before | Mac after | Linux before | Linux after |
|---:|---:|---:|---:|---:|
| 10 | 0.212 | 0.295 | 0.269 | 0.414 |
| 1,000 | 1.34 | 0.722 | 2.84 | 1.07 |
| 100,000 | 478 | 90.2 | 518 | 86.9 |
| 1,000,000 | 5,781 | 967 | 6,310 | 1,039 |

* At a million events the fit takes about a second on either machine, down from about six.
* At ten events it takes 0.08–0.15 ms longer. Both versions use 142 calls on this sample.
  [#1175](https://github.com/scikit-hep/iminuit/pull/1175) removed both sorting
  and the Numba specialization of the sum. Small fits are sensitive to fixed overhead.
* These runs use the default PDF path of `UnbinnedNLL` with a Numba-compiled model.
  The change does not affect `log=True`. All fits passed the benchmark's validity
  and parameter checks. The Numba parallel comparison uses six threads and fast math.

[Timings, interquartile ranges and round counts](../data/iminuit-2026-12-20.csv)
cover 28 cases on develop and four reference fits on each machine.
Rows starting with `test_nll[` measure one cost evaluation. The others measure fits.
The samples are synthetic and seeded. The machines were an Apple M5 Pro on macOS
(Python 3.14.10) and an Intel Core i5-14600K on Linux (Python 3.14.8).
Both used NumPy 2.5.5, Numba 0.68.1, numba-stats 1.14.0, SciPy 1.18.1 and
pytest-benchmark 5.3.1.

### Optimizers

The [December 20 optimizer comparison](../data/optimizers-2026-12-20.csv) covers
16 random targets at each of 2, 10 and 100 dimensions on the Mac.
Methods 0, 1 and 2 are MIGRAD strategies. LN_ denotes NLopt 2.11.0.
The other rows use SciPy. Calls and errors are separate medians over all
16 runs, including those that reached a limit. Convergence counts use each
solver's own success flag. With 100 parameters, strategies 0 and 1 took
57 and 113 calls per parameter. Their median maximum errors were 0.015 and
0.0000014. The example is separable, so these numbers do not predict the
ranking for correlated fits.

Run [the script](../checks/minimizers.py) in the same environment
with `nlopt==2.11.0` installed. Use `OPENBLAS_NUM_THREADS=1`. This run uses
a different random sequence from the historical table below.

### Reproduce the four fits

Run in a fresh iminuit checkout at either revision with submodules initialized.
Use a fresh environment for each build. The package metadata says 2.33.0 for both,
so record the Git revision.

```bash
git submodule update --init --recursive
git rev-parse HEAD
uv venv --python 3.14
uv pip install . numpy==2.5.5 numba==0.68.1 numba-stats==1.14.0 \
    scipy==1.18.1 pytest==9.2.0 pytest-benchmark==5.3.1
NUMBA_NUM_THREADS=6 OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest \
    'bench/test_cost.py::test_minuit_UnbinnedNLL[False-10]' \
    'bench/test_cost.py::test_minuit_UnbinnedNLL[False-1000]' \
    'bench/test_cost.py::test_minuit_UnbinnedNLL[False-100000]' \
    'bench/test_cost.py::test_minuit_UnbinnedNLL[False-1000000]' \
    --benchmark-warmup=on --benchmark-min-rounds=7 --benchmark-json=results.json
```

To reproduce the other rows, append the test IDs in the CSV to
`bench/test_cost.py::` and pass them to the same pytest command.

---

## Earlier measurements before #1175

The rest of this page records the original investigation. In these tables,
**“now” means the pre-merge build** and “without the sort” was an experimental build.
The RooFit figures below are historical and use separately generated samples.

The numbers on iminuit's [benchmark page](https://scikit-hep.org/iminuit/benchmark.html) were measured in 2022 and 2023
on a laptop from 2018. Here they are repeated on two current machines. All times are medians; the full table is in
[data/timings.csv](../data/timings.csv) (milliseconds).

| | Mac | Linux |
|---|---|---|
| Processor | Apple M5 Pro, 18 cores | Intel Core i5-14600K, 20 threads |
| "Now" | Python 3.14, iminuit 2.33 + all ready pull requests, Minuit2 6.42, pybind11 3.1.0, NumPy 2.5.5, numba 0.68.1, numba-stats 1.14.0, SciPy 1.18.1 | same |
| "2022" | Python 3.10, iminuit 2.11.2, NumPy 1.22.4, numba 0.56.0, numba-stats 1.1.0, SciPy 1.9.1 | same |

Running both sets of versions on the same machine separates new software from new hardware.

### Result

- **`UnbinnedNLL` has become much slower for large samples.** This is the only clear regression in iminuit itself, and [#1175](https://github.com/scikit-hep/iminuit/pull/1175) removes it.
- **The layer between Python and C++ is faster than in 2022.** Fits with 10 points, where this matters most, take 8–50 % less time.
- **Parallel numba costs far more for small samples than the page suggests**, because current machines have more cores.
- **RooFit has caught up.** On one thread it is now a little faster than numba.
- The comparison of minimizers and the statistical study still give the same picture.

### Unbinned fits became slower

Fit of 4 parameters with `UnbinnedNLL`, in milliseconds:

| Points | Mac 2022 | Mac now | Mac now, without the sort | Linux 2022 | Linux now |
|---:|---:|---:|---:|---:|---:|
| 1,000 | 0.68 | 1.36 | 0.72 | 0.50 | 2.84 |
| 100,000 | 90 | **479** | 87 | 33 | **516** |
| 1,000,000 | 966 | **5871** | 934 | 480 | **6323** |

Since 2.29.0 ([#1022](https://github.com/scikit-hep/iminuit/pull/1022), August 2024) the logarithms are sorted before they are summed, to make the sum more accurate.
It does not work out that way:

| Sum of 1,000,000 logarithms | Time | Relative error |
|---|---:|---:|
| Sorted, with numba (now) | 57.4 ms | 4.5e-14 |
| Sorted, without numba (now) | 26.6 ms | 0 |
| Plain `np.sum` ([#1175](https://github.com/scikit-hep/iminuit/pull/1175)) | 1.8 ms | 0 |
| Compensated sum (Neumaier) with numba | 1.9 ms | 0 |

`np.sum` adds in pairs, which is already accurate. numba's loop adds one by one, so it stays the least accurate even after sorting.
`UnbinnedNLL(log=True)` and the binned cost functions are not affected.

**Linux lost another factor of 2–3**, in all numba code and not only in iminuit. The likely reason: the numba packages of 2022 used Intel's vector math library (SVML) for `exp` and `log`,
and today's do not. `numba -s` reports "SVML Operational: True" for 0.56 and "False" for 0.68. iminuit cannot change this.

### Statements on the benchmark page

| Statement | Today |
|---|---|
| numba-stats is ten times faster than SciPy for small samples and three times for large ones | Small samples: yes, 22–25 times. Large: 1.4 times (Mac), 2.6 times (Linux). SciPy improved and numba lost SVML on Linux |
| `UnbinnedNLL` loses hardly any speed against the best handwritten function | **No longer true**: 5–6 times slower at 100,000 points. True again with [#1175](https://github.com/scikit-hep/iminuit/pull/1175) |
| A numba `cfunc` has the smallest overhead | Yes. 10 points: 0.08 ms, against 0.11 ms for a compiled function and 0.21 ms for `UnbinnedNLL` (Mac) |
| `parallel=True, fastmath=True` is fastest for large samples and slower for small ones | Yes, but see below |
| RooFit's CPU backend is comparable to numba | RooFit is now 1.2–1.6 times faster on one thread |
| The other RooFit backends are slower | Not `codegen`: it was 5 times slower than `cpu` and is now equally fast |
| Parallel numba beats RooFit by a large margin | Yes: 4.5 times (Mac) and 6 times (Linux) faster than the fastest RooFit variant at 1,000,000 points |
| Binned fits are 100 times faster | Yes: 59 times at 10,000 points, more than 1000 times at 1,000,000 |

RooFit generates its own random data, so compare it only roughly.

#### Parallel fits

Time of a fit in milliseconds, numba with `parallel=True, fastmath=True` against one thread:

| Points | Mac, 1 thread | Mac, 18 threads | Mac, 6 threads | Linux, 1 thread | Linux, 20 threads | Linux, 6 threads |
|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 0.65 | 26 | 8.7 | 0.97 | 14 | 3.6 |
| 100,000 | 91 | 40 | 27 | 93 | 27 | 18 |
| 1,000,000 | 991 | 108 | 211 | 1115 | 95 | 138 |

Starting the threads costs time on every call. With few points that makes a fit 14–40 times slower, not slightly slower.
Up to about 100,000 points, fewer threads are faster. The page should recommend `NUMBA_NUM_THREADS`.

**New option: free-threaded Python.** 400 independent fits in 4 threads ran 3.8 times faster than one after the other, with exactly the same results
([checks/threads.py](../checks/threads.py), Python 3.14t). With normal Python there is no gain. The page does not mention this yet.

### Call overhead

One call from C++ into a Python function that receives an array, on the Mac: 246 ns with 2 parameters, 264 ns with 50.
iminuit replaces pybind11's standard conversion for `std::vector<double>` with its own. That is still worth it: with the standard one the same calls take 514 and 1282 ns.

### Other minimizers

Function calls per parameter and largest deviation from the truth (medians of 16 problems, [checks/minimizers.py](https://github.com/cdeil/minuit-checks/blob/ccbcff9b2b4f936c4bfa963b91d6bba965448d91/checks/minimizers.py)):

| | 2 parameters | 10 parameters | 100 parameters |
|---|---|---|---|
| Minuit2, strategy 0 | 20 (7e-4) | 30 (1e-2) | 53 (1e-2) |
| Minuit2, strategy 1 (default) | 26 (7e-4) | 41 (2e-6) | 110 (1e-6) |
| Minuit2, strategy 2 | 31 (7e-4) | 59 (2e-6) | 218 (1e-6) |
| nlopt BOBYQA | 21 (3e-4) | 45 (6e-2) | 47 (3e-2) |
| nlopt NEWUOA | 16 (6e-5) | 34 (7e-3) | 49 (3e-2) |
| nlopt PRAXIS | 29 (5e-13) | 44 (2e-4) | 208 (2e-3) |
| nlopt SBPLX | 36 (1e-3) | 47 (9e-4) | 50 (7e-4) |
| SciPy BFGS | 22 (2e-6) | 37 (2e-6) | 90 (2e-6) |
| SciPy CG | 16 (8e-8) | 14 (7e-8) | 13 (4e-7) |
| SciPy L-BFGS-B (new here) | 16 (1e-7) | 15 (7e-7) | 16 (3e-7) |
| SciPy Powell | 43 (3e-12) | 40 (5e-12) | 49 (7e-12) |
| SciPy Nelder-Mead | 71 (3e-5) | 200 (4e+0) | 200 (1e+1) |

The discussion on the page still fits: Minuit2 is a good all-rounder, CG and Powell are best on this problem, Nelder-Mead should not be used.
L-BFGS-B is as good as CG and deserves a line. One sentence is too optimistic: strategy 0 does reduce the accuracy here from 10 parameters on (1e-2 instead of 2e-6).

### The statistical study

The notebook "Performance of cost functions" runs without changes in 21 seconds. Least-squares fits still report the right variance (ratio 0.8–1.15).
The robust losses still report 1.3 to 2.3 times too much from 30 points on, as the notebook warns.

### Problems in the benchmark code

- `doc/plots/bench.py` cannot run. It uses `Minuit.np_values`, removed in version 2.0, and has no `if __name__ == "__main__"`, which parallel processes need on macOS.
- The stored result `bench/cost.json` does not fit the current `bench/test_cost.py`; most tests have other names.
- The plots come from code that is not in the repository, so nobody can redraw them.

**Suggestion:** repair `bench.py`, add a script that draws the plots from the stored results, then update the page after [#1175](https://github.com/scikit-hep/iminuit/pull/1175) is merged.

### Repeat it

```bash
uv run --with iminuit --with numba-stats --with pytest-benchmark pytest bench/test_cost.py --benchmark-json=new.json
```

Run it in an iminuit checkout. RooFit is included if ROOT is installed; `pip install ROOT` now works on Linux and macOS (alpha version).
