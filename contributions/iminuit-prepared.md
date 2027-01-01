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

A counter for calls that returned NaN, similar to NativeMinuit.jl. The [prototype](https://github.com/cdeil/minuit-checks/blob/6b2c091/contributions/patches/iminuit-count-nan-evaluations.patch) has to be adapted to [#1407](https://github.com/scikit-hep/iminuit/pull/1407) first. In 300 fits of a peak with a free width, 297 have a count above 0 and 271 of these are valid. So it helps to explain a failed fit and says little about a good one.

**Decision:** add it, and under which name (`nnan`)?

## minos-warnings

If MINOS fails on one side, `merrors` has the flag, but nothing warns. The returned number is then the HESSE error.

**Decision:** warn by default?

## fit-history

Two tables show what a fit did. `m.fmin.iterations` lists the points that the minimizer accepted, over all retries: algorithm, call count, function value, EDM and parameters. Minuit2 stores them already, so a fit does not get slower. With `m.record_calls = True`, `m.calls` lists every call of the function, also the trial points that were not accepted and the steps for numerical derivatives, and the calls of HESSE, MINOS, profiles and contours. Both are structured arrays, and `nfcn` counts like `m.nfcn` in both.

A fit of a peak on an exponential background with five parameters makes 197 calls: 13 accepted points, 22 trial points that were not accepted, and 162 steps for derivatives.

The time of a fit does not change with recording on or off (within 3 %, 5 and 50 parameters). The record needs 8 bytes for each parameter plus 16 bytes, for each call: 0.76 MB for 50 parameters and 1,828 calls.

Not covered: calls of a user gradient, and a label that says why a call was made, which would need a hook in Minuit2. Calls of `Minuit.scipy` are recorded after [#1407](https://github.com/scikit-hep/iminuit/pull/1407).

**Decision:** both tables or only one? Are the names `iterations`, `record_calls` and `calls` and the structured arrays right? This cannot be changed after a release.

## annotations-eval-str

`Positive = Annotated[float, Gt(0)]` together with `from __future__ import annotations`: the limit is ignored without a message. `inspect.signature(..., eval_str=True)` finds it. If one annotation cannot be evaluated, everything stays as today. This replaces a [longer change](https://github.com/cdeil/minuit-checks/blob/6b2c091/contributions/patches/iminuit-string-annotations-namespace.patch) with its own lookup of names.

Few people meet this: one of 245 repositories reads limits from annotations.

**Decision:** file it, or do nothing?

## nfcn-per-minimum

A second `migrad` with 18 calls reports `FMin.nfcn` as 234, the total of the object. In Minuit2 it is the number for one minimum. The prototype agrees with Minuit2 in 500 of 500 fits, `develop` in 250. The name stays and the meaning changes, so this needs a major version. Local branch `nfcn-per-minimum` (`a92d4dc9`), no patch here.

**Decision:** is this the meaning for iminuit 3?

## minuit2-message-capture

```python
with capture_messages("INFO") as messages:
    m.migrad()
```

The messages of one fit as a list, for a bug report or a test. It works like `warnings.catch_warnings(record=True)`, collects only the messages of its own thread, and includes fits made inside of other packages. It costs nothing if it is not used. Local branch `minuit2-message-capture` (`a22d08d0`), 50 new lines in `src`, on top of `minuit2-logging-single`.

**Decision:** now, or only when somebody asks?

## FUMILI

Four steps, from `cost-predictions` to `docs-minimizers`, are described in [notes/fumili.md](../notes/fumili.md#the-changes-for-iminuit).
