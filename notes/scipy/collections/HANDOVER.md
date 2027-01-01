# How to use the loader

```bash
./fetch.sh FOLDER                  # S2MPJ (CUTEst), BenDFO, FitBenchmarking at fixed versions, 400 MB
export TESTSETS_DATA=FOLDER
```

```python
from testsets import problems

for p in problems():             # or problems(["more-wild", "neutron-muon"])
    p.name, p.source, p.dim, p.points
    p.f(x), p.g(x), p.h(x)       # value, gradient, second derivatives
    p.r(x), p.j(x)               # residuals and their derivatives
    p.x0, p.lo, p.hi             # start, limits (None if there are none)
    p.fbest, p.xbest             # lowest minimum known
    p.local                      # higher minima where a solver stopped from x0
    p.fdoc                       # minimum published in the collection, not always right
```

Needs only NumPy and SciPy. All 463 problems load with the same minima on macOS arm64 and Linux x86-64.

| Name | Problems | What for |
|---|---:|---|
| `more-wild` | 53 | small least-squares problems, near and far starts. Start here |
| `neutron-muon` | 17 | real peak fits. `f` is a χ² |
| `cartis-roberts` | 52 | 25 to 120 parameters |
| `cutest-lsq` | 190 | least squares, 64 with limits. Includes NIST |
| `cutest-general` | 151 | not least squares, 65 with limits |

## Before you interpret results

- **`f` is the sum of the squares of `r`**, without the factor 1/2 of `least_squares`. So `errordef` is 1, and the parameter errors of MINUIT have their usual meaning where `f` is a χ².
- **Only `neutron-muon` and a few others are on the scale of a χ².** Elsewhere `f` can be 1e-10 or 1e14. MINUIT stops at a fixed distance in `f`, SciPy at a relative one. So compare with an absolute and a relative criterion, or scale `f` first.
- **Use `p.fbest` and `p.local`.** A local minimizer may stop in another minimum. That is not the same as a failure. `xbest` is None if only the published value is that low.
- **Not the lowest minimum:** `LUKSAN12`, `FREURONE` and `LUKSAN22` have many minima, and lower ones than `fbest` are likely.
- **None:** `r` and `j` if the problem is not a sum of squares. `g`, `h` and `j` for `neutron-muon`, and `h` for `more-wild`, most of `cartis-roberts`, and where the collection has it wrong.
- **Do not compare run times** of CUTEst problems. The translated Python code is slow, typically below 1 ms but up to 0.1 s per call. Count calls.
- Where a function is not defined, `f` is `inf` and the derivatives are `nan`.
- The WISH peaks have errors of 1 for counts of 1e4, so their χ² is about 1e7.
- Concave problems with limits (`NCVXBQP1` to `3`, `DIAGIQ*`) have a minimum in each corner. Leave them out for fits.
- Similar versions remain, for example `FLOSP2HH`, `HL`, `HM`. Count them as one if the share of solved problems matters.

`only_ok=False` also yields copies and problems that could not be confirmed, with the reason in `p.status`.
