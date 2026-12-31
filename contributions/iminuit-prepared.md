# iminuit changes that are not filed yet

[Upstream repository](https://github.com/scikit-hep/iminuit) · Public documentation: [scikit-hep.org/iminuit](https://scikit-hep.org/iminuit/)

Filed changes are only in the [log](README.md). The [patches](patches/) apply to `develop` of 2026-12-31 (`19c95f37`), or on top of the pull request named. Each has tests, and the full test suite passes on macOS arm64 and Linux x86-64.

Background: [what differs between iminuit and Minuit2](../notes/iminuit-and-minuit2/README.md), [FUMILI](../notes/fumili.md), [call counts of SciPy](../notes/scipy-calls/README.md), [messages](../notes/messages/README.md).

## multinomial-deviance-small

`BinnedNLL` loses its precision for very large counts, as `ExtendedBinnedNLL` did before [#1389](https://github.com/scikit-hep/iminuit/pull/1389). Valid fits of 40, macOS:

| Events | Before | After |
|---:|---:|---:|
| 1e10 | 40 | 40 |
| 1e11 | 12 | 40 |
| 1e12 | 0 | 28 |
| 1e13 | 0 | 1 |

The patch uses the function that #1389 fixes, so it comes after it.

## template-impossible-bins

A bin with events is skipped if no template predicts anything there. With a background yield of 0, the bins outside the peak then drop out and the point looks good. The patch returns an infinite cost. It applies on top of [#1399](https://github.com/scikit-hep/iminuit/pull/1399).

| Fits of 100 that reach the right minimum from yields of 0 | Now | With #1399 | With this patch too |
|---|---:|---:|---:|
| Two templates, `da` or `asy` | 0 | 0 | 93 |
| Two templates, `jsc` | 0 | 7 | 100 |

**Decision:** if a yield is fixed at 0 and only that template fills a bin with events, the fit becomes invalid. This happened in 184 of 300 data sets with 300 entries per template. Today these fits are valid and ignore the events.

## nan-error-without-covariance

F = (x − 1)² with a second parameter that has no effect: HESSE fails and `m.errors` is `[0, 0]`, although x is well measured. Minuit2 stores nothing if there is no valid covariance.

**Decision:** return NaN in iminuit, or let Minuit2 return the estimate from the diagonal, or both. In 571 test fits the estimate gains one on macOS and loses none, but is arbitrary for the parameter without effect.

## migrad-call-limit

`migrad(ncall=300)` retries a failed fit up to four times with a new limit of 300 each. With a total limit, 21 of 792 fits that are valid now become invalid. All of them had used more calls than allowed.

**Decision:** a total limit, or say "per attempt" in the documentation?

## count-nan-evaluations

A counter for calls that returned NaN, similar to NativeMinuit.jl. The [prototype](https://github.com/cdeil/minuit-checks/blob/6b2c091/contributions/patches/iminuit-count-nan-evaluations.patch) has to be adapted to [scipy-counts-simple](#scipy-counts-simple) first. In 300 fits of a peak with a free width, 297 have a count above 0 and 271 of these are valid. So it helps to explain a failed fit and says little about a good one.

**Decision:** add it, and under which name (`nnan`)?

## minos-warnings

If MINOS fails on one side, `merrors` has the flag, but nothing warns. The returned number is then the HESSE error.

**Decision:** warn by default?

## matrix-diagonal-slice

`np.sqrt(np.diag(m.covariance))[:2]` raises an `IndexError`, because a slice is applied to two dimensions although one is left. Everyday code, and the fix is a few lines.

## global-correlation

With ten parameters and a correlation of −0.105 between each pair, one parameter can still be replaced by the others: its global correlation is 0.79, and its error is 1.6 times larger than with the others fixed. `m.covariance.global_correlation()` shows this. It takes 26 µs per call and nothing during a fit.

iminuit had this number until version 2.0. It was removed ([#551](https://github.com/scikit-hep/iminuit/pull/551)) because limits were thought to make it misleading. They do not: a limit rescales rows and columns, and the number stays the same.

**Decision:** bring it back?

## fit-history

`m.fmin.iterations` lists the accepted steps of a fit, over all retries: calls, function value, EDM and parameters. Minuit2 stores them already, so a fit does not get slower. Reading 26 steps takes 9 µs. Its tests conflict with those of `start-covariance`.

**Decision:** is `iterations` the right name?

## start-covariance

`m.covariance = nominal.covariance` before `m.migrad()`. For studies that fit many similar data sets. Mean calls of 300 fits each:

| | Now | With a start covariance | And `hesse()` |
|---|---:|---:|---:|
| Least squares, 6 parameters | 156 | 84 | 124 |
| Unbinned, 5 parameters | 92 | 50 | 83 |
| Binned, 5 parameters | 90 | 50 | 81 |

All fits find the same minimum. But MIGRAD trusts the matrix, so without `hesse()` the errors are off by 2 to 6 % (median) and by up to 16 % for one fit in 20, and are called accurate.

**Decision:** offer it with this warning, or always run `hesse()`?

## annotations-eval-str

`Positive = Annotated[float, Gt(0)]` together with `from __future__ import annotations`: the limit is ignored without a message. `inspect.signature(..., eval_str=True)` finds it. If one annotation cannot be evaluated, everything stays as today. This replaces a [longer change](https://github.com/cdeil/minuit-checks/blob/6b2c091/contributions/patches/iminuit-string-annotations-namespace.patch) with its own lookup of names.

Few people meet this: one of 245 repositories reads limits from annotations.

**Decision:** file it, or do nothing?

## scipy-counts-simple

After `m.scipy(method="TNC")` with a gradient, `m.ngrad` is 0. With a Hessian, `m.nhessian` is 0. If the function raises, nothing is counted. [SciPy does not report all calls](../notes/scipy-calls/README.md), so iminuit has to count.

The patch gives SciPy the object that `migrad` uses, which counts already. No lock is needed. It also makes `throw_nan`, compiled functions and `workers` with fixed parameters work. A fit of a trivial function takes −6 to +10 % more time.

**Decision:** use it in place of the [first version](https://github.com/cdeil/minuit-checks/blob/6b2c091/contributions/patches/iminuit-scipy-call-counts.patch) with wrappers and a lock? The function then gets Python floats, as in `migrad`. These raise an error for `1 / x` at 0, where NumPy gives infinity.

## nfcn-per-minimum

A second `migrad` with 18 calls reports `FMin.nfcn` as 234, the total of the object. In Minuit2 it is the number for one minimum. The prototype agrees with Minuit2 in 500 of 500 fits, `develop` in 250. The name stays and the meaning changes, so this needs a major version. Local branch `nfcn-per-minimum` (`a92d4dc9`), no patch here.

**Decision:** is this the meaning for iminuit 3?

## print-never-raises

Ctrl-C while Minuit2 prints can end Python. Of 300 interrupted runs at `print_level=2`, 43 ended this way on macOS and 40 on Linux. With the fix none did, at print levels 2 and 3, with Python and compiled functions. An error while printing no longer reaches Minuit2, and Ctrl-C is raised as usual afterwards. A broken output no longer stops the fit. With a compiled function, Ctrl-C is raised only when Minuit2 returns. [The cause](../notes/messages/README.md#from-minuit2-to-python).

It replaces [print-errors-raise](https://github.com/cdeil/minuit-checks/blob/6b2c091/contributions/patches/iminuit-print-errors-raise.patch), which needed more code.

## minuit2-logging

Every message of Minuit2 also goes to the logger `"iminuit"`, with its level and the part of Minuit2 that sent it. `print_level` still prints. [Design and measurements](../notes/messages/README.md#proposal-for-iminuit). Local branch `minuit2-logging` (`aa633df4`), on top of `print-never-raises`. The patch is not here yet, because a second variant is being built in which `print_level` goes through logging too.

**Decisions**

- Default level `ERROR`, or the level of the program? Good fits send warnings too.
- Errors at `print_level=0` go to the logger and no longer to stdout. Fine?
- Which variant?
