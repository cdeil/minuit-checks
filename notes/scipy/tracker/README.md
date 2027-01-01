# Open issues and pull requests of scipy.optimize

State: 1 January 2027. All 227 open items with the label `scipy.optimize`: 148 issues, 79 pull requests. Issues were run on SciPy 1.18.1 and 2.0.0rc1, and on old releases where a fix was suspected.

| File | Content |
|---|---|
| [index.md](index.md) | one row per item |
| [issues.md](issues.md) | triage of the 148 issues: result today, cause, fix |
| [pull-requests.md](pull-requests.md) | state of the 79 pull requests |
| [known.md](known.md) | short list for `minimize` and least squares |
| `repro/` | reproducers, named by issue number |
| `make_index.py`, `areas.py`, `data/` | make the tables |

## Issues

| Class | Issues | with label defect |
|---|---|---|
| fixed | 3 | 2 |
| partly fixed | 8 | 1 |
| still there | 64 | 45 |
| not a bug, or needs a decision | 34 | 10 |
| cannot tell | 5 | 3 |
| request met | 1 | |
| request open | 33 | |

54 issues have an open pull request. 29 issues were only read, not run; `issues.md` marks them.

### Fixed

| Issue | Before | Now | Fixed by |
|---|---|---|---|
| [13597](https://github.com/scipy/scipy/issues/13597) `lsq_linear` memory | peak 29 to 52 times the matrix, up to 1.15.2 | 2.0 times | [22763](https://github.com/scipy/scipy/pull/22763), 1.15.3 |
| [18772](https://github.com/scipy/scipy/issues/18772) `check_grad`, complex values | derivative 0 up to 1.17.1 | right | [24210](https://github.com/scipy/scipy/pull/24210), 1.18.0 |
| [23698](https://github.com/scipy/scipy/issues/23698) COBYLA, fixed parameter and constraint | error or wrong result, 1.16 to 1.18 | right | [27032](https://github.com/scipy/scipy/pull/27032), 2.0.0rc1 |

Request met: [12291](https://github.com/scipy/scipy/issues/12291), stop `least_squares` at a small cost. The callback does it since 1.16, not for `lm`.

### Worth knowing

- [22568](https://github.com/scipy/scipy/issues/22568): `curve_fit` with `trf` or with bounds can return errors that are far too small, without a warning. With the data of the issue it gives 8.1e-3 instead of 2.0e5. It drops small singular values of the unscaled Jacobian. Needs parameters of very different size.
- [26386](https://github.com/scipy/scipy/issues/26386): regression of 2.0, `line_search` raises for a large valid `c1`.
- [23161](https://github.com/scipy/scipy/issues/23161): the gradient in the example is wrong by a factor 2 in one term. With the right one L-BFGS-B converges in every version.
- [24109](https://github.com/scipy/scipy/issues/24109): happens on Linux x86-64, not on macOS arm64.

Found on the way, no issue found in a short search:

| Problem | Since | Reproducer |
|---|---|---|
| `line_search` raises TypeError for scalar `xk`, `pk` (the docs ask for arrays) | 2.0.0rc1 | `repro/line_search-scalar.py` |
| COBYLA reports success when the objective is always NaN | 1.16 | `repro/cobyla-nan.py` |

## Pull requests

- 9 are drafts, 19 have conflicts, 46 had activity since October 2026.
- 40 have no comment from a maintainer. For 26, only the basic checks ran.
- Authors: 6 by members, 34 by people with merged changes, 39 by others.
- AI use: 45 state it, 9 state none, 25 say nothing (20 of these were opened before 2026).
- [25487](https://github.com/scipy/scipy/pull/25487) is superseded: its issue is closed, and 2.0.0rc1 behaves right without it.
- 18 pull requests were run with and without the change, on a copy of 2.0.0rc1. All others were only read.

[27546](https://github.com/scipy/scipy/pull/27546) moves root finders out of `optimize`. Of the 79, only [22084](https://github.com/scipy/scipy/pull/22084) touches the same files.
