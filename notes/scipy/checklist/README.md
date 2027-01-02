# Checklist for pull requests to scipy.optimize

State: 2 January 2027, SciPy `main` at `d95afd8af`. Nothing was submitted. The patches are in `patches/`.

## Checklist for each patch

Sources: SciPy's contributor pages in `doc/source/dev/` and the pull request template. Points marked with * are not written there. They come from reading recently merged `optimize` pull requests.

**Before the work**

- [ ] I searched the open and closed issues and pull requests for the same problem. If somebody has an open pull request for it, I review that one instead.
- [ ] The behaviour today is clearly wrong. Then no discussion is needed. For a new feature, a new warning or changed defaults, I ask on the SciPy forum first.
- [ ] The code is not vendored. Changes to `subprojects/` (PRIMA, COBYQA, HiGHS), `scipy/optimize/_trlib` and `scipy/optimize/_direct` belong in the original project first.

**The change**

- [ ] One topic, and nothing unrelated in the diff. No style changes elsewhere.
- [ ] * It is small. Typical merged fixes change 10 to 50 lines in two files.
- [ ] A test fails without the fix and passes with it. It is in the existing test file, next to the tests of the same method, not in a new file.
- [ ] The test uses `assert_allclose`, `xp_assert_close` or plain `assert`, and `pytest.raises(..., match=...)`. It does not use `assert_almost_equal`.
- [ ] The docstring is right after the change. A new parameter has `.. versionadded:: 2.1.0`. A changed behaviour that users can notice has `.. versionchanged:: 2.1.0`.
- [ ] A change of speed or of the path of a solver comes with numbers, from the benchmark suite or a small script.
- [ ] I may license the code under BSD. Nothing was copied or translated from GPL, Apache or unlicensed code, or from Stack Overflow.

**Run it** (commands below)

- [ ] SciPy builds without new compiler warnings.
- [ ] All tests of `optimize` pass.
- [ ] The linter passes.
- [ ] After a change of a docstring: the doctests pass, and the page looks right.

**Commit and pull request**

- [ ] The branch is on the current `main`.
- [ ] The title has the form `BUG: optimize.minimize: what changes`, with code names in backticks. First line at most 72 characters. Prefixes: `BUG`, `DOC`, `MAINT`, `ENH`, `TST`, `DEP`, `BENCH`, `API`.
- [ ] The issue number is in the description ("Closes gh-1234"), not in the title.
- [ ] A change of documentation only has `[docs only]` on its own line in the commit message. This skips most of the CI.
- [ ] No release note in the pull request. The maintainers collect them in the wiki. Important fixes get the label `backport-candidate` from them.
- [ ] * Only a few pull requests are open at the same time.
- [ ] * I do not merge `main` into the branch again and again. I answer the review, and ask again after about two weeks of silence.

**AI policy**

- [ ] I have read every line and can explain the change and the code around it without help.
- [ ] I wrote title, description, commit text and all replies myself. AI may only translate or correct grammar there.
- [ ] The section "AI Generation Disclosure" names the tool, how it was used, and which code or text it generated. Without this section the pull request is rejected.
- [ ] A person submits it, not an agent.

## Commands

SciPy recommends [Pixi](https://pixi.sh). Run these in the clone, with the branch checked out.

```sh
git submodule update --init                       # once
pixi run build -j 4                               # build, later only what changed
pixi run -e test spin test --no-build -t scipy.optimize.tests.test_tnc     # one file
pixi run -e test spin test --no-build -s optimize -- -n 4                  # all of optimize
pixi run lint                                     # lint what differs from main
pixi run -e smoke-docs spin smoke-docs --no-build -s optimize -- --doctest-collect=api   # doctests
pixi run -e smoke-docs spin smoke-tutorials --no-build -t doc/source/tutorial/optimize.rst
pixi run docs                                     # build the pages, slow
pixi run -e bench spin bench -t optimize.BenchSmoothUnbounded              # one benchmark class
```

- To see that a test fails without the fix: `git checkout main -- scipy/optimize/<changed file>`, build, run the test, then `git checkout HEAD -- scipy/optimize/<changed file>`.
- `spin lint` compares with the local branch `main`, so update that first. It checks Python and Cython, not C.
- Four parallel test processes needed about 2 GB. The build needed 0.5 GB with a warm compiler cache.

# Branch table

One row per patch. Each is one commit on `main` and passes the linter. Titles are in the patch files as placeholders. Patches with code were built from source on macOS arm64 and tested alone, except two that are marked.

## Ready, most useful first

| Patch | Size | New tests | All `optimize` tests | Issue | Open pull requests on the same lines | Remark |
|---|---|---|---|---|---|---|
| `lbfgsb-projection-descent` | +27 -4 | 2 fail without, pass with | 3635 passed, 0 failed | none found | none | success at a wrong point next to bounds. Changes the path of some bounded fits |
| `slsqp-workspace` | +18 -0 | 1 fail without, pass with | 3637 passed, 0 failed | [25665](https://github.com/scipy/scipy/issues/25665), closed without a fix | none | heap corruption with more equalities than variables |
| `lbfgsb-nonfinite-line-search` | +20 -1 | 1 fail without, pass with | 3635 passed, 0 failed | none found; 6264 is the general question | none | success far from the minimum if the function returns `inf` |
| `curve-fit-pcov-scale` | +23 -3 | 2 fail without, pass with | 3636 passed, 0 failed | [22568](https://github.com/scipy/scipy/issues/22568) | none | wrong parameter errors for `trf` and `dogbox` with very different scales |
| `minpack-copies` | +60 -3 | 12 fail without, pass with | 3645 passed, 0 failed | [9765](https://github.com/scipy/scipy/issues/9765) | none | `x` and the returned array are shared with the user's function |
| `line-search-nonfinite` | +29 -2 | 4 fail without, pass with | 3641 passed, 0 failed | none found; 6264 | 22865, 25583, 24228 edit lines near by | BFGS and CG end at NaN |
| `slsqp-ldp-scaling` | +27 -1 | 3 fail without, pass with | 3636 passed, 0 failed | none found; 10740 looks similar | none | false success or "incompatible" with a large gradient and bounds |
| `dogbox-blocked-step` | +73 -25 | 5 fail without, pass with | 3640 passed, 0 failed | none found | none | `dogbox` stops at a point that is not a minimum |
| `lbfgsb-hess-inv-order` | +24 -1 | 2 fail without, pass with | 3636 passed, 0 failed | none found | 24228, same lines | `hess_inv` uses the updates in the wrong order |
| `powell-bounds-scale` | +21 -4 | 5 fail without, pass with | 3639 passed, 0 failed | none found | none | Powell with bounds fails for parameters below about 1e-5 |
| `doc-finite-diff-rel-step` | +16 -11 | - | docs | none found | none | wrong formula on five pages |

## Ready, smaller effect

| Patch | Size | New tests | All `optimize` tests | Issue | Open pull requests on the same lines | Remark |
|---|---|---|---|---|---|---|
| `slsqp-gradient-layout` | +16 -3 | 2 fail without, pass with | 3635 passed, 0 failed | none found | 27481, 23665, 23533 edit lines near by | strided or float32 gradient is misread. Regression of 1.16 |
| `tnc-njev` | +13 -1 | 1 fail without, pass with | 3634 passed, 0 failed | none found | none | `njev` is missing |
| `tnc-strided-scale` | +24 -0 | 2 fail without, pass with | 3635 passed, 0 failed | none found | none | strides of `scale` and `offset` are ignored |
| `tnc-nan-start` | +9 -1 | hangs without | 3634 passed, 0 failed | none found | none | endless loop for NaN in the start |
| `tnc-inputs` | +21 -6 | 2 fail without, pass with | 3635 passed, 0 failed | none found | none | start outside the bounds; lists as options |
| `minpack-diag-length` | +11 -0 | 12 fail without, pass with | 3645 passed, 0 failed | none found | none | short `diag` is read past its end. A too long `diag` now fails as well |
| `trf-zero-start` | +19 -5 | 3 fail without, pass with | 3639 passed, 0 failed | 26918, closed by its reporter | none | `trf` stays at a start that is zero and on the bounds |
| `lsq-callback-result` | +45 -2 | 7 fail without, pass with | 3643 passed, 0 failed | none found | none | callback gets values that do not belong to `x` |
| `trust-region-nhev` | +36 -3 | 8 fail without, pass with | 3645 passed, 0 failed | none found | none | `nhev` is off by one |
| `fixed-variable-options` | +30 -2 | 9 fail without, pass with | 3642 passed, 0 failed | none found | none | `IndexError` with one step per variable |
| `trust-constr-singular-jacobian` | +15 -1 | 1 fail without, pass with | 3636 passed, 0 failed | none found | none | redundant equality is not noticed |
| `slsqp-rank-tolerance` | +11 -1 | 1 fail without, pass with | 3634 passed, 0 failed | none found | none | regular problem is called singular |
| `trust-krylov-quasi-newton` | +21 -1 | 2 fail without, pass with | 3637 passed, 0 failed | none found | none | fails with `BFGS()` and `SR1()` |
| `minimize-scalar-disp` | +15 -3 | 3 fail without, pass with | 3636 passed, 0 failed | none found | none | `disp=1` prints too much; the user's options are changed |
| `zeros-callback-error` | +19 -0 | 2 fail without, pass with | 3637 passed, 0 failed | none found | none | solver continues after an exception |
| `doc-minimize-page` | +22 -15 | - | docs | none found | none | callback text is next to issue 23570 |
| `doc-option-pages` | +19 -12 | - | docs | none found | none |  |
| `doc-trust-region-options` | +74 -20 | - | docs | none found | none |  |
| `doc-trust-constr-options` | +5 -4 | - | docs | none found | none | contradicts `trust-constr-barrier-tol`: use one |
| `doc-least-squares` | +10 -9 | - | docs | none found | none |  |
| `doc-curve-fit-leastsq` | +15 -12 | - | docs | none found | none |  |
| `doc-line-search` | +5 -4 | - | docs | none found | none |  |
| `doc-old-function-examples` | +9 -4 | - | docs | none found | none |  |
| `doc-optimize-tutorial` | +11 -12 | - | docs | none found | none |  |

## Needs work or a decision first

| Patch | Size | New tests | All `optimize` tests | Issue | Open pull requests on the same lines | Remark |
|---|---|---|---|---|---|---|
| `trust-constr-barrier-tol` | +13 -1 | 2 fail without, pass with | 3633 passed, **2 failed** | none found | none | **breaks two existing tests** of `differential_evolution` (new warnings in the polishing step). Costs 35 to 60 % more calls |
| `trust-constr-nonfinite` | +24 -1 | 6 fail without, pass with | 3641 passed, 0 failed | none found | 27114, same function | 2 of 20 fits that failed before now report success at a wrong point |
| `cobyla-equality` | +20 -2 | 3 fail without, pass with | 3636 passed, 0 failed | none found | none | vendored code: belongs in PRIMA first |
| `trust-krylov-combined` | +90 -19 | 12 fail without, pass with | 3645 passed, 0 failed | none found | none | vendored code: ask whether to fix here or in trlib. Part of it is fixed there |
| `curve-fit-rank-warning` | +16 -1 | 4 fail without, pass with | 3638 passed, 0 failed | none found | none | new warning for users: ask on the forum first. Needs `curve-fit-pcov-scale` |
| `dogbox-scaled-cauchy` | +20 -4 | 7 fail without, pass with | 3642 passed, 0 failed | none found | none | needs `dogbox-blocked-step`. Changes paths with `x_scale` |
| `bfgs-hess-inv-last-update` | +16 -1 | 4 fail without, pass with | 3637 passed, 0 failed | none found | 21787, 22865, same lines | changes `hess_inv` of most fits; effect mostly small |
| `trust-constr-nhev` | +24 -2 | 1 fail without, pass with | 3634 passed, 0 failed | none found | none | changes the meaning of a number: ask first |
| `tnc-preconditioner-sign` | +9 -1 | 1 fail without, pass with | 3634 passed, 0 failed | none found | none | no clear gain. The test uses a number of calls and may fail on other machines |
| `trust-constr-cg-box` | +20 -7 | 1 fail without, pass with | 3634 passed, 0 failed | none found | 27114, near by | no effect on results seen |
| `lsap-bad-alloc` | +37 -1 | not run (Linux) | built only together with the others | none found | none | exotic. The test runs only on Linux |

## Wait: an open pull request of somebody else covers the same code

| Patch | Size | New tests | All `optimize` tests | Issue | Open pull requests on the same lines | Remark |
|---|---|---|---|---|---|---|
| `copy-user-gradient` | +20 -2 | 3 fail without, pass with | 3639 passed, 0 failed | none found | 25624, 25583, 27481, same line | 25624 rewrites this line |
| `fd-hessp-step` | +18 -4 | 5 fail without, pass with | 3641 passed, 0 failed | none found | 27090, 25624, same lines | 27090 rewrites this function |
| `newton-cg-curvature` | +27 -1 | 3 fail without, pass with | 3638 passed, 0 failed | 19268 tried it, closed | 25583, 27491, same function | review those two first |
| `newton-cg-final-jac` | +11 -3 | 3 fail without, pass with | 3636 passed, 0 failed | none found | 25583, 27491, same function | also conflicts with the two other changes of this loop |
| `callback-x-copy` | +25 -2 | 3 fail without, pass with | 3643 passed, 0 failed | none found | 26458, 25583, 27491, same lines | small, can follow |
| `direct-memory-cap` | +31 -24 | not run | not built | none found | 27016, same file | 27016 replaces the file |
| `doc-tnc-options` | +7 -8 | - | docs | none found | 27287, same docstring |  |

## Where our own patches overlap

| Patches | Kept | Why |
|---|---|---|
| `trust-constr-nonfinite`, `trust-constr-nan` | the first | It passes the tests of both. The second fails 5 of 8 tests of the first: with `inf` or with a finite-difference gradient it still stalls |
| `trlib-zero-curvature`, `trust-krylov-breakdown` | both, joined as `trust-krylov-combined` | The same C lines. The first adds the limits and the restart, the second the scaling with the gradient. The joined patch passes the tests of both |
| `slsqp-gradient-layout`, `copy-user-gradient` | the first | It also handles float32. The line of the second is rewritten by pull request 25624 |
| `tnc-strided-scale`, `tnc-inputs` | both | They merge without conflict. By reading, `tnc-inputs` alone also cures the strides, so they could become one |
| `newton-cg-final-jac` with `newton-cg-curvature` and `callback-x-copy` | all wait | They change the same loop, and two open pull requests rewrite it |
| `trust-constr-barrier-tol`, `doc-trust-constr-options` | the second for now | One changes the code, the other describes it as it is |

## How it was tested

- macOS arm64, Python 3.14, OpenBLAS, SciPy built from source. 31 patches were tested on `main` at `9f70ac696`, the last 11 at `d95afd8af`. The two commits between them touch none of the patched files. All patches are now on `d95afd8af`.
- `main` alone: 3,633 passed, 0 failed.
- **All patches together**, except `trust-constr-barrier-tol`, `newton-cg-final-jac`, `direct-memory-cap` and the ones that were replaced: all tests of `optimize` pass (3,818), the fit tests of `stats` pass (479), the 59 doctests of `optimize` and its tutorial pass. The whole `stats` suite was not finished, because one of its tests needs more than 2 GB.
- **`lbfgsb-projection-descent`**, script `lbfgsb_bounds.py`, success reported at a wrong point:

| Problems | `main` | with the patch | Calls |
|---|---|---|---|
| 1,000 quadratic functions with bounds, condition 1e3 | 18 | 0 | 15,582 / 15,588 |
| the same, condition 1e5 | 67 | 2 | 24,918 / 25,253 |
| 300 Rosenbrock fits with upper bounds | 7 | 0 | 9,190 / 9,023 |
| 300 Rosenbrock fits without bounds | 0 | 0 | 15,815 / 15,815 |

- **`curve-fit-pcov-scale`** with the reproducer of issue 22568: for a scale of 1e14 the error of one parameter was 1e-29 times the right one, now it is right.
- **Not done:** Linux, Windows, 32-bit, other BLAS libraries, the array API tests, SciPy's benchmark suite, and the rendered documentation. `direct-memory-cap` was not built. The new test of `lsap-bad-alloc` runs only on Linux.
- GitHub searches were by keyword. "None found" does not prove that nobody reported it.
