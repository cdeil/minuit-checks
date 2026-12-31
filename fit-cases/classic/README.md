# Classic nonlinear benchmarks

`classic.fixtures.suite()` yields 141 cases covering 11 standard synthetic
objectives. Every objective has an analytic gradient and 90 cases expose a
residual vector. The dimensions are 1, 2, 3, 10, 20 and 100. All fits are
unconstrained. The model definitions use NumPy and the fit collection's
`Case` interface.

| Family | Dimensions | Cases | Feature |
|---|---|---:|---|
| Trigonometric | All six | 18 | Dense shared term and periodic equivalent minima |
| Penalty I | All six | 18 | Stiff radial penalty and a positive minimum |
| Discrete boundary value | All six | 18 | Sparse symmetric stencil with mesh-dependent residual scale |
| Broyden banded | All six | 18 | Asymmetric nonlinear stencil |
| ARWHEAD | 2, 3, 10, 20, 100 | 15 | Quartic terms coupled by one coordinate |
| Griewank | All six | 18 | Product coupling with periodic local basins |
| Styblinski–Tang | All six | 18 | Separable quartic with two unequal wells per coordinate |
| Beale | 2 | 3 | Polynomial residuals with a narrow valley |
| Brown badly scaled | 2 | 3 | Three residuals with parameters in very different units |
| Helical valley | 3 | 3 | Angled valley with a branch cut |
| Chebyquad | 1, 2, 3 | 9 | Matching polynomial moments with permutable nodes |

The MINPACK problems use the published initial point, the same point multiplied
by ten, and a deterministic perturbation chosen for each family. ARWHEAD uses
the all-ones CUTEst start and the same labeling for its variants. Griewank and
Styblinski–Tang use three defined starts chosen to probe different basins. The
initial step for coordinate `i` is `0.1 * max(1, abs(start[i]))`. Read the
MINPACK formulas and start conventions in section 3 and section 4 of the
[original test collection](https://doi.org/10.1145/355934.355936).
The scalar definitions come from the [ARWHEAD problem specification](https://github.com/ralna/SIF/blob/master/ARWHEAD.SIF),
[Generalized Descent for Global Optimization](https://doi.org/10.1007/BF00933356),
and [Experiments in Nonconvex Optimization](https://doi.org/10.1016/0893-6080(90)90029-K).

## Independent targets

- Beale, Brown badly scaled and Helical valley have zero residual at
  `(3, 0.5)`, `(10^6, 2 * 10^-6)` and `(1, 0, 0)`, respectively.
  The helical angle follows the published branch for nonzero first coordinate.
  The negative second axis and the origin of the first two coordinates use a
  finite residual convention with an undefined gradient.
- Trigonometric has zero residual at the origin and at independent full-turn
  shifts of the coordinates. Griewank also reaches zero at the origin, and its
  quadratic term and its one-minus-product term are each nonnegative.
- For Penalty I, fixing the radius makes the linear sum of the coordinates
  largest when all coordinates equal a nonnegative value `t`. The cost
  then reduces to `n * a * (t - 1)^2 + (n * t^2 - 1/4)^2`,
  with `a = 10^-5`. It decreases up to `t = 1/(2 * sqrt(n))`.
  The stationary cubic `2 * n * t^3 + (a - 1/2) * t - a = 0` is
  increasing from there to `t = 1` and determines the minimum.
- The discrete boundary residual is the gradient of a coercive and strictly
  convex energy. The energy is the sum of half the squared neighbor
  differences, including the zero endpoints, and
  `h^2/8 * sum((x[i] + t[i] + 1)^4)`. The energy has one minimizer,
  at which the residual is zero.
- For Broyden banded, each residual component is strictly negative on its
  lower face `x[i] = -0.7` of the box `[-0.7, -0.3]^n`. Its local
  contribution is `-2.115` and subtracting up to six neighbor terms can
  increase it by at most `1.5`. On the upper face the local contribution
  is `0.265` and the neighbor contributions are nonnegative. These face
  signs guarantee a zero by the multidimensional intermediate value theorem.
- For ARWHEAD, each quartic term can be written as
  `(u - 1)^2 * ((u + 1)^2 + 2) + v^2 * (2 * u^2 + v^2)`,
  where `v` is the shared last coordinate. All terms vanish when
  `v = 0` and the other coordinates are one.
- For Styblinski–Tang, negating a positive coordinate lowers its quartic.
  Its negative stationary point is the unique negative root of
  `4 * t^3 - 32 * t + 5 = 0`. Evaluating that stationary value gives
  `n * (-4 * t^2 + 15 * t/8)` for the whole objective.
- For Chebyquad, let `z = 2 * x - 1`. The two- and three-node cases
  match the uniform moments through degree two and three, respectively,
  using nodes symmetric about zero in `z`. The one-node case uses two
  moments. Its objective is `z^2 + (2 * z^2 - 2/3)^2`, minimized at
  `z^2 = 5/24` with value `13/48`.

The criterion uses an absolute gap of `1e-4` by default. Penalty I uses
`1e-3` times its reference value so the stopping gap reflects the scale of
its cost. Discrete boundary value uses `1e-4 * n * h^4`. Its residual
entries naturally scale as `h^2` at fixed continuum error. The smallest
eigenvalue of the discrete Laplacian is `4 * sin(pi * h/2)^2`, so this
criterion implies a root-mean-square coordinate error of at most `0.00125`.
Scoring uses the objective value and accepts equivalent minimizers.

Run the mathematical verification from `fit-cases` with NumPy and pytest
installed. It checks every gradient and residual at two points per case,
reference witnesses where available, and independent identities for both
discrete systems.

```sh
python -m pytest -q classic/test_classic.py
```
