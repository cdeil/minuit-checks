# Does each contour vertex have the requested cost?

[Minuit2 in C++](contour.cpp) and [minuit2-rs](contour.rs) fit the same
quadratic with three free parameters. There are no limits. Start MIGRAD
at the exact minimum (0, 0, 0) with steps of 0.1, then ask `MnContours`
for the contour in x and y at `Up = 1`.

$$
F(x,y,z) = x^2 + \frac{(y - \rho x)^2}{1-\rho^2} + (z - x + 2y)^2.
$$

At every (x, y) the best z is x − 2y, so the last term vanishes.
For ρ = 0 the profile is x² + y² and the contour is the unit circle.
We score each returned vertex against that analytic profile. We use
[ROOT's crossing tolerance](https://github.com/root-project/root/blob/aa1e51a402bfe1fdf04f5cf54a8a505f8fe72a95/math/minuit2/src/MnFunctionCross.cxx#L38-L45)
of 1% of `Up` as a diagnostic. The percentage measures the error in
the objective increment. It does not estimate statistical coverage.

## Results

Each entry gives **vertices outside 1%** and the largest absolute error
in the objective increment as a fraction of `Up`.

| Solver | Ellipse, ρ = 0.6, 4 points | Circle, 8 points | Circle, 64 points |
| --- | ---: | ---: | ---: |
| [GooFit Minuit2 6.42.00](https://github.com/GooFit/Minuit2/tree/035820a70b41c3e29dafa1ea564b884b56ef0599) | 0, < 10⁻¹⁴ | 0, < 10⁻¹⁴ | 24, 0.0154663 |
| [minuit2-rs 0.7.1](https://github.com/machine-made/minuit2-rs/tree/bf6f3680fa36c62ff5e6a6198c731d9e69324828) | 4, 0.5625 | 4, 0.818182 | 60, 0.825378 |
| [Proposed Rust change #64](https://github.com/machine-made/minuit2-rs/pull/64) at [815880c](https://github.com/machine-made/minuit2-rs/tree/815880c43a2d68537b2bad3bd9d9b34cdf08c455) | 0, < 10⁻¹⁴ | 0, 0.000401468 | 0, 0.000745823 |

### Why does the C++ result get worse with more points?

When splitting the 32-point circle, each chord midpoint has radius
`r = cos(π/32)` and score `r² ≈ 0.990393`. That is already within 1%.
[MnFunctionCross](https://github.com/root-project/root/blob/aa1e51a402bfe1fdf04f5cf54a8a505f8fe72a95/math/minuit2/src/MnFunctionCross.cxx#L139-L145)
accepts the midpoint's score and returns a predicted correction
`a = 1/r − 1`. [MnContours](https://github.com/root-project/root/blob/aa1e51a402bfe1fdf04f5cf54a8a505f8fe72a95/math/minuit2/src/MnContours.cxx#L313-L365)
applies this correction along a scaled normal. At angle θ = 7π/32
that normal has length `2/cos(θ)`, giving a new score
`(r + 2a/cos(θ))² ≈ 1.01546635`. The point now lies outside 1%.
The C++ example records all calls during contour construction.
None of the 24 offending points was evaluated within 10⁻¹⁰ in the (x, y) plane.

### Why does the Rust result miss the circle?

In [0.7.1](https://github.com/machine-made/minuit2-rs/blob/bf6f3680fa36c62ff5e6a6198c731d9e69324828/src/contours/mod.rs#L169-L191),
midpoint evaluations hold z at its fitted value of zero. For example,
the returned point (−1/√11, 1/√11) costs 1 at z = 0. After minimizing
over z it costs only 2/11. The ellipse exposes a separate problem with
the [four initial points](https://github.com/machine-made/minuit2-rs/blob/bf6f3680fa36c62ff5e6a6198c731d9e69324828/src/contours/mod.rs#L89-L108).
At the rightmost point x = 1, y must be 0.6. Setting it to zero
raises the profile to 1.5625. The proposed change passes both checks.

## Reproduce

From the repository root, run `checks/profiles/run.sh`. Pass `cpp` or
`rust` to run only one side. The C++ build needs Bash, curl, shasum, tar,
CMake and a C++17 compiler. The Rust build needs Cargo with Rust 2024
support. Both fetch the pinned public sources. Temporary files under
`$MINUIT_CHECKS_DATA/tasks` (default `~/data/minuit-checks/tasks`) are
removed on exit.

To test ROOT directly, run
`ROOT_REPO=/path/to/root checks/profiles/run.sh root` with a clone containing
[13fa475](https://github.com/root-project/root/commit/13fa4754e611b6dafe036acd253b5e841ea5b4d2).
The command builds the standalone Minuit2 libraries from a Git archive.
The two source files linked above match this commit byte for byte.
On macOS ARM64 this build also produced 0 of 8 and 24 of 64 points
outside 1%, with a worst miss of 0.0154663 in the 64-point case.

Run `checks/profiles/run.sh points` with Python 3 to regenerate the
[plotted vertices](../../docs/issues/points.json). The keys `goofit`,
`rust`, and `pr64` follow the table order. Each list preserves the
library's vertex order. The first point appears once.
The file was generated on macOS ARM64 with Apple Clang 21 and Rust
1.100.1. Linux x86-64 with GCC 16.2.1 and the same Rust version reproduced
the table. Vertex order and last digits can vary across platforms.
