# Full ROOT validation of eight branches and their combination

[Test counts](tests.tsv) · [Fit comparisons](numerics.tsv) · [Exact patches](patches/) · [Procedure](../validation-1231/README.md)

Reference is [ROOT 5a24534344](https://github.com/root-project/root/tree/5a24534344ecfc010308504c07caa97495aa58d6). The build with RooFit, the standalone Minuit2 tests and the 252,000 fits follow the [earlier validation](../validation-1231/README.md), on macOS arm64 and Linux x86-64. Both references were built again from a fresh archive. They give the same outcome for every test as the earlier ones.

No branch and no combination changes the outcome of an existing test.

| Branch | New test fails on the reference | Release / ASan / CTest | ROOT, macOS | ROOT, Linux | Changed fits of 252,000, macOS / Linux |
|---|---|---|---|---|---|
| reference | | 30 / 30 / 14 | 720 of 721 | 724 of 725 | |
| `minos-linear-profile` | yes | 31 / 31 / 14 | 720 of 721 | 724 of 725 | 26 / 18 |
| `minos-status-failed-calls` | yes | 31 / 31 / 14 | 720 of 721 | 724 of 725 | 0 / 0 |
| `hesse-wrapper-status` | yes | 31 / 31 / 14 | 720 of 721 | 724 of 725 | not run |
| `hesse-call-budget` | yes | 31 / 31 / 14 | 720 of 721 | 724 of 725 | 1 / 0 |
| `call-counts`, five patches | all five | 35 / 35 / 14 | 720 of 721 | 724 of 725 | 27 / 18, only reported counts |
| `weighted-one-dim` | only with assertions | | 720 of 721 | 724 of 725 | |
| `roofit-minos-errors-rerun` | both | | 720 of 721 | 724 of 725 | |
| `roofit-invalid-status-wall` | one of two | | 720 of 721 | 724 of 725 | |
| all of them and four more | 17 of 19 | 44 / 44 / 14 | 720 of 721 | 724 of 725 | 31 / 18 |

The test columns are the same on both platforms. The combination also has `seed-edm`, `fixed-limit-value`, `matrix-move-storage` and `minos-covariance`.

## Tests

- `testHistFactory` fails on the reference and with every branch. The same eight of its cases fail each time, all fits with the `cpu` backend. [cases.py](cases.py) compares the single GoogleTest cases in the reports, about 4,000 per build. None changes. CTest shortens long outputs, so some cases are not in this count.
- The new tests ran against the full reference build with only the test files replaced, see [newtests.sh](newtests.sh). Two of 19 pass there.
  - `LoggedErrorsWithoutWallKeepStatus` protects behavior that the reference already has. An [earlier version](../../audit-2026-12-31/diagnostics/roofit-invalid-status.patch) of the RooFit patch broke it.
  - `WeightedOneDimensional` needs assertions, which the RelWithDebInfo build does not have. Compiled with assertions it aborts on the reference and passes with the patch, see [assert.sh](assert.sh).
- On Linux the reference leaks 1,424 bytes in the Debug unit tests, and so does each branch. The combination includes the matrix fix and has no leak.
- `testRWLock` did not stall in any run.

## Fits

No branch changes MIGRAD or loses a valid result.

**`minos-linear-profile`.** All changes are improvements. [profile_levels.py](../validation-1231/profile_levels.py) minimizes the profiles independently.

| | macOS | Linux |
|---|---:|---:|
| Changed fits | 26 | 18 |
| New valid sides, all correct | 25 | 12 |
| New complete contours, all correct | 25 | 18 |
| Lost or moved sides and contours | 0 | 0 |
| Largest level error of a side, in % of `Up` | 0.08 | 0.04 |
| Largest level error of a contour point, in % of `Up` | 0.34 | 0.14 |

In one of the 26 fits the MINOS error becomes valid and the contour remains incomplete.

**`hesse-call-budget`.** One fit on macOS changes, with a constant of up to 10^10 in the FCN. HESSE stopped at the call limit and now finishes.

| Error divided by the correct error | p0 | p1 | p2 | p3 |
|---|---:|---:|---:|---:|
| HESSE from the user state | 0.999 | 1.000 | 1.000 | 1.000 |
| HESSE on the minimum | 0.284 | 0.623 | 0.801 | 1.026 |

The first is an improvement. The second is not. The fit was invalid before and is now valid with covariance status 3, but the errors are too small. The reference gives the same numbers if HESSE is called with a limit of 100,000, so the patch only removes the limit that hid them. In this setting 1,740 of 11,941 fits on the reference already have an error that is wrong by more than a factor of 2 after HESSE on the minimum, and 0 of 12,000 without the constant. See [hesse-errors.py](hesse-errors.py).

**`call-counts`.** The number of FCN calls does not change. Reported counts of MINOS (21 / 11 fits) and contours (27 / 18) were too small and are now equal to the actual ones, see [records.py](records.py).

**Combination.** On macOS 31 fits change. 26 are from `minos-linear-profile`, one more from `call-counts`, one from `hesse-call-budget` and three from `seed-edm`, which [alone](../validation-1231/numerics.tsv) changes three. New sides and contours are the same as with `minos-linear-profile` alone. There is no interaction.

## Repeating it

[patches](patches/) has the diffs from the reference that were tested. `merged-all` is the combination, and `tests-only` its changes to the three test files. The changed lines are the same as in the [second review](../../audit-2027-01-01/held-review/), the [audit](../../audit-2026-12-31/) and the [EDM study](../edm/).

Run [prepare.sh](../validation-1231/prepare.sh) for a directory `run`, copy the patches to `run/patches`, and put the scripts of this folder in its parent, with a copy of the `patches/` folder of this repository in `scripts/`. Then, in `run`

```sh
bash ../standalone.sh 3
bash ../full.sh "$HOME/code/oss/root" 8
export PYTHONPATH=../scripts/patches/root/validation-1231
uv run --no-project --with numpy --with scipy python ../records.py hesse-call-budget call-counts merged-all
uv run --no-project --with numpy --with scipy python ../hesse-errors.py hesse-call-budget
```

[collect.py](collect.py) reads `full.log` in the parent directory, which is the output of `full.sh`.
