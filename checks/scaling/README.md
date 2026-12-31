# Does changing flux units fix the fit?

**Use sensible units. A distant upper limit still matters.** A positive flux of 1.5 × 10⁻¹² erg cm⁻² s⁻¹ becomes a factor of 1.5 in Gammapy. The optimizer works on that factor. MINUIT then applies its own limit transformation.

[A photon-counting fit](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/minos#a-source-with-uncertain-background) starts at zero, where the default scale can stay at 1. Using the starting step helps MIGRAD here. A separate [MINOS check](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/minos#2--an-interior-fit-in-small-units) shows why ROOT still needs to handle small physical units directly.

[Should iminuit rescale automatically?](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/iminuit/scaling) A correlated fit shows why a model written directly in local units can do better than an affine wrapper.

## What Gammapy does

1. [Fit.optimize](https://github.com/gammapy/gammapy/blob/238150f754406a0520136f44637078d9aef6c405/gammapy/modeling/fit.py#L195-L218) calls autoscale **before** choosing the backend. The mechanism also serves other solvers.
2. [Parameter](https://github.com/gammapy/gammapy/blob/238150f754406a0520136f44637078d9aef6c405/gammapy/modeling/parameter.py#L525-L595) defaults to a linear transform and `scale10`. For nonzero x the scale s is 10 raised to floor(log₁₀ |x|). Zero leaves the current scale unchanged. Optional log and square-root transformations change the shape of the problem.
3. [The iminuit adapter](https://github.com/gammapy/gammapy/blob/238150f754406a0520136f44637078d9aef6c405/gammapy/modeling/iminuit.py#L212-L237) passes a factor, its limits and a step. For linear scaling these are x/s, [a/s, b/s] and error/s. With no usable error it starts with one factor unit.
4. [The callback](https://github.com/gammapy/gammapy/blob/238150f754406a0520136f44637078d9aef6c405/gammapy/modeling/iminuit.py#L19-L52) restores model values for each trial. [Covariance](https://github.com/gammapy/gammapy/blob/238150f754406a0520136f44637078d9aef6c405/gammapy/modeling/covariance.py#L74-L92) uses the derivatives of the inverse transformations.

The [power-of-ten default](https://github.com/gammapy/gammapy/commit/4ba599113) predates the [optional nonlinear transforms](https://github.com/gammapy/gammapy/pull/4218). Small coordinates, multiple units and different scales are reasons to do this independently of specific MINUIT bugs.

## Same fit in two coordinate systems

Run `uv run --python 3.13 checks/scaling/flux.py`. [The script](flux.py) uses the actual Gammapy 2.2 adapter, iminuit 2.33.0 and synthetic data. Reported values below are all in units of 10⁻¹². The start and exact minimum are 1.5. The objective is ((x − 1.5)/0.1)². Both runs use the same physical step of 0.1.

| Allowed flux | Scaling | First call | Result | σ from covariance | Calls |
|---|---|---:|---:|---:|---:|
| ≥ 0 | Off | 1.499911 | 1.499911 | 0.097392 | 16 |
| ≥ 0 | scale10 | 1.5 | 1.5 | 0.1 | 13 |
| [0, 4] | Either | 1.5 | 1.5 | 0.1 | 13 |
| [0, 10⁹] | Either | 953.674 | 1.500909 | 0.099984 | 42 |

macOS arm64, CPython 3.13.14. Counts and rounding depend on the build. The one-sided case uses the released wheel, which predates [ROOT #24613](https://github.com/root-project/root/pull/24613). It illustrates sensitivity to units in that version.

With two limits MINUIT uses the fraction of the interval already covered. Linear scaling cancels exactly in real arithmetic.

```text
(x/s − a/s) / (b/s − a/s) = (x − a) / (b − a)
```

With a lower bound alone the square-root formula contains a fixed 1. Changing units can therefore change the numerical behavior substantially. A user who only means “nonnegative” can omit the upper limit. Keep a real physical upper limit.

## Where scaling belongs

| Layer | Recommendation |
|---|---|
| Gammapy | Keep units and model-specific choices here. Scale values, steps, bounds and covariance consistently. Convert profile endpoints through the full inverse map. See the [interval regression and patch](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/gammapy). |
| iminuit | Show how to choose a meaningful starting step in physical units. Its [default step](https://github.com/scikit-hep/iminuit/blob/382dc9c54cd93ac9aa3e250bfe1020241637b0a4/src/iminuit/util.py#L1510-L1511) is 1% of the absolute start or 0.1 at zero. Avoid silently normalizing a second time. |
| ROOT C++ | Handle roundoff and boundary decisions where they arise. Use local steps or curvature to scale search directions and finite differences. Test equivalent physical fits across units. Avoid inferring a physical scale from the magnitude of the start, especially at zero. |

Optional nonlinear transforms are a model choice. A log flux cannot express an exact zero and can flatten the search near zero. It changes derivatives, step sizes and how intervals map back. A log transform is inappropriate as an automatic repair for a fit whose null hypothesis is zero flux.

The optional log and square-root transformations need their own step conversion. [A log example and 2,040 trials](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/gammapy/scaling.md) illustrate a failure even after the linear scaling step.

## After ROOT's one-sided fix

[The native comparison](root.cpp) repeats the same physical flux measurement directly in C++ with starts 1.5 and 0.3 and six units ranging from 10⁻¹⁸ to 10¹². Run [the three builds](../root/two-sided/run.sh) from the repository root with `patches/root/two-sided/run.sh /path/to/root`.

- With one lower limit and a unit of 10⁻¹², the [ROOT parent](https://github.com/root-project/root/commit/13fa4754e611b6dafe036acd253b5e841ea5b4d2) already recovers 1.5 and σ = 0.1. Its one-sided fix removes the deficit seen in the released Python wheel here.
- With two limits [0, 10⁹], all six unit choices still make MIGRAD start at 953.674, even with #24707.
- With free or lower-bounded X expressed as 10¹² times the flux, MIGRAD can mark 0.3 valid without approaching 1.5. [Two ROOT proposals and 2,160 additional fits](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/scaling) show when changing units, adjusting the initial inverse Hessian or preserving small positive curvature helps.

The [Minuit.scipy experiment](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/iminuit/scipy) separates bounds passed to SciPy, the transfer back to ROOT and the steps used for HESSE. Even when all three work, choosing the scale still matters for the search.

## Regenerate the [Scaling page](https://christophdeil.com/minuit-checks/scaling/)

Run from minuit-checks with uv, Node, CMake, Git, Bash and a C++17 compiler. The ROOT clone needs both public commits listed [here](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/two-sided). The committed measurements are from macOS arm64. Inspect any differences in the recorded counts and labels when updating them.

```sh
set -eu
root="$HOME/code/oss/root"
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
out=$(mktemp -d "$tasks/scaling.XXXXXXXX")
trap 'rm -r "$out"' EXIT
uv run --python 3.13 checks/scaling/flux.py > "$out/flux"
patches/root/two-sided/run.sh "$root" > "$out/builds"
patches/root/scaling/run.sh "$root" > "$out/grid"
node checks/scaling/record.mjs "$out/flux" "$out/builds" "$out/grid" > "$out/measurements.json"
cp "$out/measurements.json" docs/scaling/
```
