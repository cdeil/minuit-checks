# iminuit patches prepared on 2026-12-31

[Upstream repository](https://github.com/scikit-hep/iminuit) · Public documentation: [scikit-hep.org/iminuit](https://scikit-hep.org/iminuit/)

The base is iminuit `origin/develop` at `27c13b6c`. Apply these patches in order where they depend on each other.

- `contour-rounding.patch`, then `contour-incomplete.patch`.
- `constraint-scale.patch`, then `constraint-dense-scale.patch`.
- `poisson-deviance-scale.patch`, then `multinomial-deviance-scale.patch`, then `cost-mixed-dtypes.patch`.

To reproduce the later single-topic `poisson-deviance-fit` alternative, start at `27c13b6c` and apply `poisson-deviance-scale.patch` followed by the [one-bin regression](../../../ports/cost-fits/poisson-fit-test.patch). The [grid](../../../ports/cost-fits/README.md#regression-on-iminuit-develop) tests both NumPy and Numba. The original batch below is unchanged.

Use `hesse-wide-limit-test.patch` with a Minuit2 build that includes the upstream two-sided transformation fix. All branches are local. The [audit](../../../iminuit-audit.md) records the measurements and validation.

To run the regression tests, use a checkout or an archive of the appropriate commit with the Minuit2 submodule populated. Build a fresh wheel with `uv build --wheel --python 3.14` and install the wheel and the `test` dependency group in a clean environment. A branch that only changes Python can reuse the same compiled extension. Run `pytest -n 3 -q -p no:cacheprovider -o addopts="" tests` and `uvx prek run -a`. On headless Linux, set `QT_QPA_PLATFORM=offscreen`.

- Run `python contour-grid.py` with the base and with either contour patch applied. The comparison for limit clipping uses the fixed random seed and default Minuit2 contour implementation. The 2,000 deliberately bounded fits exercise roundoff that can pass below the lower limit or above the upper limit.
- **Held.** The independent SciPy grid found regressions, so the reviewed batch excludes `scipy-hesse-step.patch`. To reproduce the earlier grid, run [the SciPy fit grid](../scipy/grid.py) with the base and with the patch rebuilt. The script prints a row per fit and labels each row `pass`, `miss`, or `error` according to the fit position, covariance and status.
- Run [the cost checks](../cost-audit/check.py) and [the fit comparison](../cost-audit/fits.py) from the respective base and patched environments.

## Rebuild the reviewed batch

[batch.py](batch.py) uses a temporary bare repository and three-way Git merges to reconstruct the 24 compatible changes on top of `27c13b6c`. It verifies the complete tree ID `43e7a3f526adbb13bddcc2fabb9fea6c1de467b6` before writing an archive. It needs a local iminuit clone with the pinned commit, plus its populated Minuit2 submodule for building. The command leaves the source checkout unchanged. Use a fresh scratch directory and set `IMINUIT_REPO` to an absolute path.

```bash
here=$PWD
out=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/iminuit-replay
mkdir -p "$out/source"
python batch.py "$IMINUIT_REPO" "$out/batch.tar"
tar xf "$out/batch.tar" -C "$out/source"
git -C "$IMINUIT_REPO/extern/Minuit2" archive 035820a70b41c3e29dafa1ea564b884b56ef0599 | tar xf - -C "$out/source/extern/Minuit2"
cd "$out/source"
uv venv --python 3.14 "$out/env"
. "$out/env/bin/activate"
uv build --wheel --python "$VIRTUAL_ENV/bin/python" --out-dir "$out/dist"
uv pip install --reinstall-package iminuit --group test "$out"/dist/*.whl
pytest -n 4 -q -p no:cacheprovider -o addopts="" tests
python "$here/../cost-audit/check.py" --edges
```

The archive excludes the held SciPy patch and the two update-trial patches. It also omits a separate workflow and README change from #1380 that was included in the initial combined run. A fresh macOS wheel from this archive passed 1,144 tests with two skips and completed 3,752 numerical checks. The installed Python sources were compared byte for byte with the archive.

## Rebuild the Minuit2 update trial

Archive iminuit at `27c13b6c` into scratch storage and apply [the trial patch](minuit2-master-trial.patch). The Minuit2 version recorded in Git remains 6.42.00. Build the candidate using the standalone files from a separate ROOT source archive instead. With a local ROOT clone in `ROOT_REPO` and an empty directory in `trial_root`, use the following commands.

```bash
git -C "$ROOT_REPO" archive 5a24534344 math/minuit2 math/mathcore/inc \
    math/mathcore/src core/foundation/inc LICENSE LGPL2_1.txt | tar -xf - -C "$trial_root"
cmake -S "$trial_root/math/minuit2" -B "$trial_root/configure" -Dminuit2_standalone=ON
```

Copy the populated `math/minuit2` directory to `extern/Minuit2` in the archived iminuit source before building its wheel. Run the normal suite, the separate [HESSE regression](hesse-wide-limit-test.patch), and the [MINOS regression](minos-float32-test.patch). The MINOS regression is expected to fail with this unmodified ROOT snapshot and pass with the released Minuit2 dependency.
