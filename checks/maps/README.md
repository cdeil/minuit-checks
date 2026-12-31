# Does a different curve solve the limits problem?

[Try the curves and compare the results](https://christophdeil.com/minuit-checks/transforms/maps.html) · [Precision experiment](../wasm/precision/) · [ROOT #24707](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/two-sided)

**Prefer a stable formula today. Test a search in bounded coordinates separately.** The current sine lets an unconstrained optimizer use either endpoint at a finite internal position. The price is zero slope there. This is a property of any differentiable map that reaches a bound. If it had a nonzero slope, one direction would leave the interval. An activation function changes more than the arithmetic.

| Choice | Advantage | Cost |
|---|---|---|
| One limit, √(1 + u²) − 1 | Nearly linear for large steps. [Stable near zero](https://github.com/root-project/root/pull/24613) after rearranging. | Flat at zero. The 1 defines a scale. |
| One limit, u² | Extremely simple. Includes zero. | Still flat at zero. Large steps grow quadratically. |
| Two limits, sine | Smooth repeated turns. Both endpoints reachable. | Flat ends, repeated copies of the minimum. Subtraction can erase small distances. |
| Two parabolas joined at the midpoint | Simple square and reflection. | Flat ends. The second derivative jumps where the pieces meet. |
| Absolute value or linear reflection | Unit slope between turns. | No unique derivative at a turn. A Hessian there has no usual meaning. |
| Softplus or sigmoid | Monotone, no repeated minima from folding. | A finite input cannot reach an exact zero in real arithmetic. Floating-point saturation can nevertheless give zero with zero slope. |
| Bound-aware optimizer | Can use a one-sided derivative to distinguish “stay” from “move”. | Needs feasible search directions, step scaling and explicit handling of active constraints. |

[LMFit](https://lmfit.github.io/lmfit-py/bounds.html) also uses MINUIT-style transformations. [Stan](https://mc-stan.org/docs/reference-manual/transforms.html#lower-and-upper-bounded-scalar) uses the sigmoid for two bounds and the exponential for a single lower bound. Our one-sided comparison uses softplus, which grows linearly for large positive inputs. A sampling transform need not serve an optimizer that should report an exact zero. A sigmoid also flattens as the edge approaches. Just clipping x inside the cost creates a flat region outside the box.

**Follow-up.** Sixteen accepted misses for the local angle were traced to [an early exit in ROOT](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/edm). The same failure occurs without a transformation. Changing the curve can change which starting points trigger this exit.

## Does extra precision fix the real search?

[Native driver](native.cpp) · Same 544 ordinary starts, analytic gradient. Numbers are **passing fits**. All builds store the internal coordinate as double. To isolate arithmetic, the diagnostic build changes just the transformation header and source from long double to double in a temporary archive, rebuilding all callers. This would change the C++ ABI and is purely an experiment.

| Transformation | Apple silicon | Linux x86-64 | WebAssembly |
|---|---:|---:|---:|
| Parent 13fa475, native long double | 446 | 534 | 542 |
| Parent, forced double | 446 | 442 | 442 |
| Draft 69784e8, native long double | 542 | 542 | 542 |
| Draft, forced double | 542 | 542 | 542 |
| Narrow, forced double | 542 | 542 | 542 |
| Significant bits in native long double | 53 | 64 | 113 |

With the draft, both remaining misses have a target of 3.99 and start at the upper limit 4. They finish very close to 4 with excess cost about 0.010000001, barely above the comparison threshold. The draft also separates the minimizer's starting rule from conversion. Compare precision **within a revision** to isolate the type change.

**A limit of 10¹⁴.** Take target 1.5, start 0.3, σ = 0.1 and the linear correlation below. On Linux the first evaluation is near 95,367,401 in all three trials. The early displacement is a policy choice. The parent with forced double gives 1.498801, invalid. Native long double gives 1.500205, valid, with σ = 0.08511. The draft with forced double gives 1.500010, valid, with σ = 0.09986.

**Keep the qualification.** With numerical gradients the native draft passes 466, 474 and 474 ordinary starts in table order. Only 150, 146 and 146 of 198 interior cases meet the independent covariance check with analytic gradients. The narrow candidate preserves ordinary rounding in [RooFit](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/root/two-sided/ci.md). Across both groups on the Mac its numerical-gradient runs lose 12 draft passes and recover eight. The 12 losses are rejected fits. Among the ordinary starts it also has six accepted misses instead of two. The extra four finish near zero with a target of 0.01 and σ = 0.1. Improving one formula cannot choose a reliable finite-difference step.

## Changing the curve versus changing the solver

[Python driver](methods.py), iminuit 2.33.0, SciPy 1.18.1, NLopt 2.11.0. Mac results, analytic derivatives except BOBYQA. Linux and numerical-gradient results are selectable [on the site](https://christophdeil.com/minuit-checks/transforms/maps.html#fits). The released wheel uses an earlier ROOT than the native comparison.

| Solver | Starts in [0, 4] / 544 | Across wide box / 128 | Accepted misses across both |
|---|---:|---:|---:|
| MIGRAD, native limits | 446 | 80 | 2 |
| Same, divide x by the step | 446 | 83 | 2 |
| MIGRAD, local sine or stable root | 544 | 101 | 16 |
| MIGRAD, parabolas | 544 | 103 | 16 |
| MIGRAD, sigmoid or softplus | 534 | 85 | 3 |
| Same, larger initial inset | 544 | 113 | 0 |
| MIGRAD, linear reflection | 544 | 67 | 3 |
| SciPy L-BFGS-B | 544 | 64 | 0 |
| Same, 60 line-search steps allowed | 544 | 128 | 0 |
| SciPy TRF | 544 | 128 | 0 |
| SciPy dogbox | 532 | 128 | 12 |
| NLopt BOBYQA | 526 | 114 | 0 |

- **Alternatives to sine.** Divide x by the initial step. Near the end closer to the start, map distance as W sin²(u/√W) or u² in step units, reflecting at either end. Keep the same origin throughout. With one bound use the stable root or u². For sigmoid and softplus, the minimum starting distance is 10⁻¹² or 0.1 steps. This decision matters as much as the shape here. At a linear fold choose a one-sided slope for the analytic run.
- **Experimental wrappers.** Only the first two rows use native limit metadata, step rules and starting displacement. The alternatives pass an unconstrained coordinate with half the distance between the two converted, feasible step endpoints as its step. They have no native MINOS limit flags. One MIGRAD pass, no SIMPLEX retry. Counts do not isolate just the activation function.
- **Direct bounds.** [Basin](../wasm/basin/) and [SciPy L-BFGS-B](https://docs.scipy.org/doc/scipy/reference/optimize.minimize-lbfgsb.html) check the projected gradient. Raising SciPy’s maxls from 20 to 60 resolved all 64 long-search failures here. [SciPy TRF](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html) uses residuals, distance to the bounds and reflected steps. Dogbox uses a rectangular trust region. Disabling both cost and step stopping tests recovered the 12 misses but lost three long searches on the Mac. [NLopt BOBYQA](https://nlopt.readthedocs.io/en/latest/NLopt_Algorithms/#bobyqa) builds local quadratics without derivatives. We use unit starting steps in scaled coordinates and absolute tolerances of 10⁻⁸. All methods use a nominal 1,000-evaluation setting. Solvers account for work differently.
- **A cheap challenge to a claimed solution.** With x in step units, try a step opposite the true gradient, projecting x back into the allowed box. Try lengths 1, ½, ¼ and ⅛. Look for an actual cost reduction over 0.01. This detected all 16 accepted misses for both local sine and parabolas with analytic gradients. The check is separate from the solver and has access to the exact gradient even in the numerical runs. No improvement found is inconclusive.

## Design

Let z = (x − target)/σ. Fit F = z² + (y − 0.8 g(z))² with g(z) = z or asinh(z). At any x we know the optimal y = 0.8 g(z), so the profile cost is exactly z². The optimum x is the target projected onto the interval. A pass requires solver success, feasibility and excess cost in [−10⁻⁸, 0.01] evaluated at the returned point. A missed threshold is specific to this experiment. For a separate curvature check, require an interior target at least σ from either limit, a passing fit, accurate covariance status and a propagated standard deviation within 1% of σ.

Start y at 1 with step 1. Use σ = 0.1 or 1 as the x step. Eight targets from −1.5 to 4.5. Limits [0, ∞), [0, 4], [0, 10⁹], [0, 10¹⁴]. Start x at 0, 10⁻¹², 0.3 or 3.8, also 4 for the smallest box. The separate long searches start at 80% or 100% of each wide interval. All cases share a simple parabolic profile. The known step scale and residual structure favour some solvers. Use these cases to look for failure modes. They do not predict performance on other models.

## Reproduce

Run from minuit-checks. The ROOT clone needs both public [revisions](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/two-sided). Native runs require Bash, CMake, Git, patch and C++17. The optional WebAssembly run uses Emscripten 6.0.0 and Node's WASI runtime. It executes the full C++ driver in Node. The page reads those recorded counts. The curve illustrations use JavaScript.

```sh
root="$HOME/code/oss/root"
base="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/maps"
mkdir -p "$base"
uv run --python 3.14 checks/maps/methods.py > "$base/python-mac"
BANDS=1 checks/maps/native.sh "$root" "$base/mac"
WASM=1 BANDS=1 checks/maps/native.sh "$root" "$base/wasm"
```

[BANDS=1](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/root/two-sided/band.md) adds the 1% candidate and precision sweep. Repeat the first two runs on Linux with output names python-linux and linux. Bring both sets of results into the same directory. To regenerate the site data

```sh
node checks/maps/record.mjs "$base"/{python-mac,python-linux,mac,linux,wasm} > docs/transforms/maps.json
```

Use `--rows` on the Python command for individual results. Native summaries report analytic flag, far-start flag, total, passes, accepted misses, interior cases, good σ and infeasible trials. The bits line reports the platform type even in a forced-double experiment. Native results use Apple Clang 21 and GCC 16.2.1. The Python script checks map inverses and derivatives first.
