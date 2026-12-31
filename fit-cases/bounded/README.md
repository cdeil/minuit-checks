# Bounded nonlinear fits

This suite contains 69 cases across seven synthetic data-fitting families. Cases
use external coordinates, finite starts, positive nominal steps, and one-sided
or two-sided parameter limits. The mixed boxes include unconstrained nuisance
coordinates. Starts span ordinary guesses, near limits, and exact limits. Some
global minima lie on one or several active limits.

| Family | Parameters | Cases | Model |
| --- | ---: | ---: | --- |
| `attenuation` | 1 | 9 | Transmission across multiple path lengths |
| `power-law` | 2 | 9 | Power-law calibration with multiplicative errors |
| `gaussian-beam` | 3 | 9 | Gaussian beam profile in log intensity |
| `line-blend` | 2 | 9 | One triangular line registered to a two-line trace |
| `noise-regression` | 3 | 9 | Gaussian regression with an unknown common noise scale |
| `polarimetry` | 3 | 9 | Intensity from a rotating linear polarizer |
| `response-bank` | 10, 20, 100 | 15 | Saturating readouts with overlapping adjacent-channel measurements |

`bounded.fixtures.suite()` returns a fresh list of `Case` objects. For repeated
starts of one model and box, the target and parameter bounds are identical.
Every case supplies an analytic gradient. Five families also supply residual
vectors for their squared-error objectives. The Gaussian log-likelihood uses
`up=0.5`. Wrapped polarization phases represent the same optimum modulo π.

## Reference objectives

- **Attenuation.** At each path length the two readings are the exact
  transmission plus and minus a perturbation. Their squared error is twice
  the squared model discrepancy plus a constant. Every path's discrepancy is
  minimized by clipping the true attenuation to the permitted interval.
  [IUPAC Gold Book, Beer–Lambert law](https://goldbook.iupac.org/terms/view/B00626)
- **Power law.** In log amplitude and slope, the model is affine and the squared
  loss is a strictly convex quadratic. The deterministic noise is orthogonal
  to the design. When one parameter is capped, its value is held at the cap
  and the other coefficient is computed from its scalar normal equation.
- **Gaussian beam.** The log of a Gaussian is a quadratic in position. With
  symmetric sampling around the true center, the linear coefficient is
  orthogonal to the constant and quadratic terms. Profiling the height and
  center leaves a convex quadratic in curvature, which is monotone in width.
  The clipped width and the profiled coefficients are feasible in each box.
- **Line blend.** The objective is the integrated squared difference between
  the model and trace. The autocorrelation of a triangular line is piecewise
  cubic, with its maximum at zero shift. The two observed lines are separated
  enough that their correlations with any single translated template never
  overlap. With nonnegative fitted height, the best center maximizes the
  correlation, so each true center is clipped to the box and the two
  candidates compared. Fitted height is the clipped correlation divided by the
  squared template norm. When both centers are feasible, the smaller line has
  a strict interior local minimum above the global minimum.
- **Noise regression.** Known relative uncertainties weight a Gaussian
  likelihood. Weighted centering makes the intercept and slope orthogonal,
  so their independent projections minimize weighted residual sum of squares
  `RSS` for every positive scale. The profiled scale is `sqrt(RSS / n)`
  projected to the scale interval.
- **Polarimetry.** Equally spaced analyzer angles separate the constant from
  the two sinusoidal coefficients and from the added fourth harmonic. After
  choosing the mean and profiling the nonnegative contrast, the loss is
  nonincreasing in phase alignment `cos(2 * (phase - true_phase))`. The phase
  candidates are the feasible true phases modulo π and the interval endpoints.
  [OpenStax University Physics, Polarization](https://openstax.org/books/university-physics-volume-3/pages/1-7-polarization)
- **Response bank.** Each channel setting is mapped monotonically to a
  saturating response in `(0, 1)`. Direct readings and adjacent averages give
  a strictly convex quadratic in the response coordinates. The readings are
  constructed so the reference gradient in those coordinates vanishes off the
  active limits and points into increasing loss for all feasible moves from
  the active limits. The gap anywhere in the box is a positive-semidefinite
  quadratic plus the nonnegative directional term from that gradient.

Only Python and NumPy are required to construct the suite. Run the mathematical
checks with pytest from `fit-cases`.

```bash
python -B -m pytest -p no:cacheprovider bounded/test_bounded.py
```
