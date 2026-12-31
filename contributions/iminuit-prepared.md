# iminuit changes that are not filed yet

[Upstream repository](https://github.com/scikit-hep/iminuit) · Public documentation: [scikit-hep.org/iminuit](https://scikit-hep.org/iminuit/)

Filed changes are only in the [log](README.md). The [patches](patches/) here apply to `develop` of 2026-12-31, or to the pull request named.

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

## string-annotations-namespace

`Positive = Annotated[float, Gt(0)]` together with `from __future__ import annotations`: the limit is ignored without a message, because the name is looked up in the wrong module. Limits that are written out work. With Python 3.14 and without the import, the alias works too.

**Decision:** is this worth one more lookup in `describe`?

## nan-error-without-covariance

F = (x − 1)² with a second parameter that has no effect: HESSE fails and `m.errors` is `[0, 0]`, although x is well measured. Minuit2 stores nothing if there is no valid covariance.

**Decision:** return NaN in iminuit, or let Minuit2 return the estimate from the diagonal, or both. In 571 test fits the estimate gains one on macOS and loses none, but is arbitrary for the parameter without effect.

## scipy-call-counts

After `m.scipy(method="TNC")` with a gradient, `m.ngrad` is 0. With a Hessian, `m.nhessian` is 0. The patch counts in the functions that are given to SciPy. It costs 0.2 µs per call.

**Decision:** compare with what SciPy counts first, and choose one definition.

## migrad-call-limit

`migrad(ncall=300)` retries a failed fit up to four times with a new limit of 300 each. With a total limit, 21 of 792 fits that are valid now become invalid. All of them had used more calls than allowed.

**Decision:** a total limit, or say "per attempt" in the documentation?

## count-nan-evaluations

A counter for calls that returned NaN, similar to NativeMinuit.jl. The patch applies on top of [scipy-call-counts](#scipy-call-counts). In 300 fits of a peak with a free width, 297 have a count above 0 and 271 of these are valid. So it helps to explain a failed fit and says little about a good one.

**Decision:** add it, and under which name (`nnan`)?

## minos-warnings

If MINOS fails on one side, `merrors` has the flag, but nothing warns. The returned number is then the HESSE error.

**Decision:** warn by default?

## print-errors-raise

Ctrl-C while Minuit2 prints can end Python: 33 and 10 of 300 trials in two setups with `print_level` above 0. The [message study](../notes/messages/README.md) has the cause.

**Decision:** three designs. This patch passes the interrupt on. A shorter one never raises while printing and has no public patch yet. The third sends the messages of Minuit2 to Python logging.
