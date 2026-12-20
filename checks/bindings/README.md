# What reaches Python through minuit2-rs?

Run the [three-wheel comparison](run.sh) from the repository root with Bash, curl, tar, shasum, uv, a native compiler and Cargo with Rust 1.86 or later. It builds each pinned revision in its own target directory with its own lockfile. The script creates an isolated Python 3.13 environment under `$MINUIT_CHECKS_DATA/tasks` (default `~/data/minuit-checks/tasks`) and removes it on exit.

```sh
checks/bindings/run.sh
```

To test an installed `minuit2` wheel alongside `iminuit==2.33.0` and NumPy against the corrected numerical behavior, run `python checks/bindings/check.py`. Use `--expect-bug` only to require the historical failure for comparison.

## Does MINOS respect a bound?

Minimize `x² + y²` with −0.3 ≤ x ≤ 1.5 and `errordef = 1`. The profile is x². The interval ends at +1 on the right. On the left it reaches the limit −0.3 before reaching the target level. A capped endpoint must carry a limit flag. It is not a level crossing.

[The check](check.py) clears the objective trace after MIGRAD and HESSE. It records only calls during MINOS and adds each signed error to the fitted x to recover the endpoint. These are the observed macOS arm64 values, rounded.

| Wheel source | Smallest trial x | Lower endpoint | Upper endpoint | Lower limit flag | Interval valid |
|---|---:|---:|---:|---|---|
| [0.7.1](https://github.com/machine-made/minuit2-rs/commit/bf6f3680fa36c62ff5e6a6198c731d9e69324828) | −1.300 | −1.000 | 1 | yes | no |
| [#68 at e553f5a](https://github.com/machine-made/minuit2-rs/commit/e553f5a2b27d9233bb3e1f8fbb2e510b88477774) | −1.300 | −1.000 | 1 | yes | no |
| [#59 at fc394c6](https://github.com/machine-made/minuit2-rs/commit/fc394c618d2e201dad4547264b4224572d74e340) | −0.300 | −0.300 | 1 | yes | yes |

With limits [−1.5, 0.3], the same failure occurs on the upper side. 0.7.1 and #68 try x ≈ 1.3 and return an endpoint near 1. Both #59 and iminuit 2.33.0 respect each bound and return the correct intervals [−0.3, 1] and [−1, 0.3].

The flag alone misses the out-of-range evaluation. [#59](https://github.com/machine-made/minuit2-rs/pull/59) addresses this in the Rust solver. [#68](https://github.com/machine-made/minuit2-rs/pull/68) changes Python dependencies independently. A minimal Rust consumer that requests both PyO3 0.30.1 and the `minuit2/python` feature hits a Cargo `links` conflict on 0.7.1 and resolves on #68. The script tests dependency resolution separately because building one wheel cannot detect this conflict.

## Two passing numerical checks

- **HESSE.** For `c + x² + ((y − 0.8x)/0.6)²` with c fixed between the two free arguments, the inverse quadratic form has diagonal entries 1 and off-diagonal entries 0.8. All three Rust builds returned that two-by-two covariance in free-parameter order within 10⁻⁶. The script compares it directly with rows and columns 0 and 2 of the full three-by-three iminuit covariance.
- **Contours.** For `offset + x² + 4y²` at offsets 0 and 100, every vertex must raise the cost by 0.5 when `errordef = 0.5`. Both axis orders are tested. The largest observed absolute level error was about 3 × 10⁻¹¹. For iminuit, we set `cl=0.9` and divide the desired increment by the two-degree-of-freedom χ² quantile `2 log(10)` to get its errordef. The Rust binding [uses errordef directly](https://github.com/machine-made/minuit2-rs/blob/bf6f3680fa36c62ff5e6a6198c731d9e69324828/src/python.rs#L1381-L1428). A [floating nuisance parameter](../profiles/) changes the problem.

The [upstream Python tests](https://github.com/machine-made/minuit2-rs/tree/bf6f3680fa36c62ff5e6a6198c731d9e69324828/python/tests) already cover the API and array shapes. The covariance and level checks can stand alone. The stricter MINOS check needs the bounded-profile change.
