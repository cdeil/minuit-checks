# Which recovery rules work on new problems?

[Compare a fit](https://christophdeil.com/minuit-checks/fit-cases/) · [All 15 policies](results.md) · [Earlier experiment](../experiments/README.md) · [Blind policy interface](../../skills/evaluation/policy.md)

**Preserve the original start when trying a different solver.** A residual warm start gave the most passes among the rules below on the classic sample. Trying one reflected point helped on the bounded sample. Each can also lose a fit that one ordinary MIGRAD pass got right. Record the original point, a common call budget and all attempts before deciding which result to keep.

## Protocol

The [original sample](../README.md) and [first holdout](../holdout/README.md) were already available when three additional rules were written. Separate authors created the [classic](../classic/README.md) and [bounded](../bounded/README.md) samples without running any fits or seeing the rules. We fixed the policy files before scoring either new sample. The 210 new cases require only generated inputs. Each can be replayed independently. [Policy hashes](frozen.sha256) · [Fixture hashes](inputs.sha256)

Every run starts at the same supplied point. Each budget of 300, 1,500 or 10,000 covers all attempts. We count a complete objective or residual evaluation as one FCN, and a complete analytic gradient as one Grad. The combined budget is FCN + Grad. The raw counts remain separate because these operations can have different costs. Only a Minuit result can pass. Selection prefers valid results and then the smallest finite objective. The independent score checks the domain and reevaluates that point against the fixture's target. No target, case name or reference parameter is available to the policy.

The 449 cases give 1,347 case and budget pairs, or 20,205 policy runs per machine. Replaying all 8,604 records from the earlier experiment matched the original raw records within each machine exactly. The new runs used iminuit 2.34.0, NumPy 2.5.5 and SciPy 1.18.1 with single-threaded linear algebra. macOS arm64 used Python 3.14.10 and Linux x86-64 used Python 3.14.8. Both machines passed 345 tests. Some cases intentionally share data, start families or targets. These counts describe the collection. They do not estimate success probabilities for arbitrary fits.

| Rule | Original / 450 | First holdout / 267 | Classic / 423 | Bounded / 207 | Classic gains / losses | Bounded gains / losses |
|---|---:|---:|---:|---:|---:|---:|
| One numerical MIGRAD pass | 237 | 185 | 190 | 138 | — | — |
| [Residual warm start](../experiments/structured.py) | 359 | 210 | 287 | 147 | 100 / 3 | 17 / 8 |
| [Prefer a gradient from the original point](direct.py) | 362 | 208 | 261 | 157 | 74 / 3 | 20 / 1 |
| [Fit directly and compare a least-squares alternative](paired.py) | 342 | 208 | 274 | 147 | 85 / 1 | 15 / 6 |
| [Try a start reflected in finite intervals](reflect.py) | 330 | 229 | 261 | 169 | 74 / 3 | 38 / 7 |

Counts above use macOS. Gains and losses compare each policy with one numerical MIGRAD pass at the same budget. Direct and reflected starts coincide on the unconstrained classic cases, which all supply gradients. The paired and reflected rules begin with the same direct Minuit pass. The rule named `direct` uses a residual solver first if there is no gradient and the budget permits. The three recent rules can therefore differ even in the absence of limits.

## Keep these short counterexamples

- [Three trigonometric coordinates](https://christophdeil.com/minuit-checks/fit-cases/?suite=classic&search=trigonometric%2F3%2F10x&policy=structured&budget=1500). One MIGRAD pass reaches `3.99e-6` in 150 FCN calls. The residual warm start uses 104 residual vectors, 53 other FCN calls and one gradient, returns valid at `0.002574` and misses the `0.0001` tolerance. This single case explains all three classic losses for this rule. Running directly with the supplied gradient and tighter tolerance reaches `3.39e-11` in 148 FCN and nine gradient calls.
- [One hundred coordinates](https://christophdeil.com/minuit-checks/fit-cases/?suite=classic&search=trigonometric%2F100%2Fstandard&policy=direct&budget=10000). Numerical MIGRAD reaches `6.87e-5` after 7,076 calls. The direct gradient policy exhausts the budget at 9,991 FCN and nine gradient evaluations. Reserving enough calls for the numerical checks at the end of MIGRAD is important at large dimension.
- [Phase at an upper limit](https://christophdeil.com/minuit-checks/fit-cases/?suite=bounded&search=polarimetry%2F3%2Ffield-stop-far&policy=structured&budget=300). MIGRAD reports a valid solution with phase `0.20000000000000007` when the upper limit is `0.2`. A domain check can fail before the model returns a number. The same issue explains the seven losses for the reflected rule on macOS, across several cases. The benchmark scores each returned point as supplied.

The classic residual warm start used 268,521 FCN and 1,263 Grad against 287,518 FCN for one pass. Its median ratio of total calls on shared successes was 0.861. The bounded reflected rule used 95,165 FCN and 2,087 Grad against 84,028 FCN. Its median ratio on shared successes was 1.320. A valid status cannot detect a competing basin. An extra start can help, but should pay for its extra calls on the intended problem family.

## Which limits fail?

We rebuilt the same iminuit commit `27c13b6` on ROOT `5a24534344` three times. Only `MnParameterTransformation.cxx` varies. The older file at `bd7641b6a8` matches the source vendored in iminuit 2.34.0 byte for byte. The intermediate file has [the one-sided change](https://github.com/root-project/root/commit/79810f9b58a8896db60f2444bfd589007c14714d). The current file includes [the two-sided change](https://github.com/root-project/root/commit/3218bb19295fd1f7e69f74ebb49a3ab519280105). The official wheel was also replayed separately. [Build](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/root/profile-precision/build.sh) · [Strict scorer](../check_bounds.py)

| macOS, 3,105 bounded trials each | Calls outside | Trials with such calls | Results outside | Passes | Gained / lost vs old file |
|---|---:|---:|---:|---:|---:|
| Release wheel | 612,072 | 340 | 128 | 2,261 | 0 / 0 |
| Older file | 612,072 | 340 | 128 | 2,261 | — |
| One-sided change | 1,008 | 45 | 45 | 2,344 | 83 / 0 |
| Current file | 0 | 0 | 0 | 2,389 | 128 / 0 |

All 128 outside results were marked valid. The largest excursion was five floating-point steps at the bound. Projecting each result back onto its interval *after scoring* satisfied the independent target in all 128. This diagnostic separates a rounding error from a failure to locate a minimum. It cannot protect the model during the fit. Some high-dimensional examples repeatedly evaluate with one coordinate just beyond its bound. The release wheel used 1,274,851 FCN and 14,785 Grad across the 3,105 trials. Each call with any coordinate outside counts once.

On Linux every version scored 2,387 passes, with no outside evaluations or returns. The new transforms add 24 passes to the macOS residual warm start, reaching 171, and ten to the reflected rule, reaching 179. On Linux the corresponding counts are 169 and 179. These are measurements of changes already in ROOT.

## Does the skill help?

The [original three policy authors in each group](../../skills/evaluation/results.md) wrote their programs with or without the fitting skill. Those programs were reused unchanged. The three guided policies passed 263, 259 and 266 classic pairs. The unguided policies passed 267, 268 and 263. On bounded fits the corresponding counts were 156, 146 and 158 versus 158, 158 and 152. These overlapping ranges offer no clear advantage for the skill. The comparison tests six specific programs. It does not evaluate whether an agent explains uncertainty honestly, verifies gradients, or chooses a suitable model.

## Reproduce

From `fit-cases/`, with uv and Python 3.14 available, choose fresh output directories. The scripts use the existing `MINUIT_CHECKS_DATA` convention. The first run uses the published wheel. The additional build needs CMake, Ninja, rsync, a C++ compiler, ROOT and iminuit source repositories at the referenced commits. A second checkout of a different branch is unnecessary.

```sh
out=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/fit-generalization
bash generalization/replay.sh "$out/first"
"$out/first/env/bin/python" publish.py "$out/first" --extended --output "$out/scores.json"
git -C "$IMINUIT" archive -o "$out/iminuit.tar" 27c13b6c2b423f9a4d95aea8b5807d4b6173a768
bash ../patches/root/profile-precision/build.sh "$ROOT" "$out/iminuit.tar" "$out/wheels" \
    release642 old-limits one-sided base
PYTHON="$out/first/env/bin/python" bash generalization/replay.sh "$out/limits" "$out/wheels"
"$out/first/env/bin/python" check_bounds.py "$out/limits" --wheel "$out/first/bounded-all.jsonl"
```

Run the first command on the other platform and bring the four JSONL files into `"$out/other"`. Add `--other "$out/other"` to the publication command to regenerate the tables on standard output. The browser snapshot uses one entry per case, budget and policy. Each entry is `[flags, nfcn, ngrad, nresidual, attempts, outside, nonfinite]`. The four low bits mark valid, target reached, any capped attempt and selected point outside the domain. Outside and nonfinite are counts of calls. Bulky traces are regenerated locally.
