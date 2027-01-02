# MIGRAD: valid fits that are stuck at a limit

**With a limit on a parameter, MIGRAD can report a valid minimum at the limit although the function falls inwards.** The smallest example has two parameters and the default settings:

```python
from iminuit import Minuit

def f(x, y):                      # the minimum is 0 at (1, 2)
    return 10 * (y - 2 - 0.9 * (x - 1)) ** 2 + (x - 1) ** 2

m = Minuit(f, 0, 0)
m.limits["x"] = (0, None)
m.migrad()                        # valid, accurate, x = 0, y = 1.1, f = 1, EDM = 6e-19
```

## Why

- MINUIT fits limited parameters in internal coordinates. The derivative of the transformation is zero at a limit. So the internal gradient is zero there, and with it the EDM, whatever the function does.
- Such a point is a *maximum* in the internal coordinate. MIGRAD knows this: the second derivative that it has just calculated is negative (−2.0 in the example).
- Nothing looks at it. HESSE finds the −2.0 too, adds 2.5 to the diagonal to make the matrix positive, and calls the covariance accurate.

Present in ROOT 5a24534344 and 6.42.00 with nearly the same numbers.

## The change

[The patch](../../contributions/patches/root-migrad-stuck-at-limit.patch): before a fit is accepted, look for parameters with limits and a negative second derivative. Try one or two steps inwards. If the function falls by more than the EDM goal, continue from there. Otherwise the result stays as it is.

## Realistic fits

`real.py`: 1,500 data sets for each of four families (template yields ≥ 0, a peak on a background, a fraction in [0, 1], a sum of exponentials), three starts each. "Stuck" means valid, and the function falls by more than 0.01 if one parameter alone moves. macOS arm64.

| Strategy | Stuck before | Stuck after | Right before, not after | Calls |
|---:|---:|---:|---:|---:|
| 0 | 1,250 of 18,000 | 149 | 0 | +8.0 % |
| 1 (default) | 685 | 6 | 1 | +5.3 % |
| 2 | 337 | 3 | 2 | +2.0 % |

The start decides. At strategy 1, 651 of the 685 started with a parameter on its limit, 18 near the truth and 16 from a crude guess. A signal yield that starts at 0 stays there in 15 % of the fits. The extra calls are those of fits that used to stop too early: if the result does not change, they are below 0.03 %. The three "lost" fits end at a lower value than before, but are not valid.

## Convex functions in a box

The minimum is unique and known. "Wrong" means valid and more than 0.01 above it, in units of the error definition. Seeds 10000 to 19999, six condition numbers from 1 to 1e5, numerical gradient, macOS arm64. Linux x86-64 agrees within a few fits.

| Limits | Strategy | Wrong before | After | Worst before | After |
|---|---:|---:|---:|---:|---:|
| two-sided | 0 | 1,373 of 59,994 | 251 | 10,900 | 68 |
| | 1 | 675 | 11 | 1,510 | 2.5 |
| | 2 | 121 | 5 | 5.1 | 0.4 |
| lower, upper, both or none | 0 | 5,118 of 59,995 | 2,216 | 24,300 | 2,180 |
| | 1 | 1,308 | 120 | 24,300 | 69 |
| | 2 | 311 | 15 | 170 | 1.0 |

- **What remains is another problem.** At strategy 0 the covariance is never checked, so the EDM can be too small in a narrow valley. At condition 1e5 this happens with HESSE too.
- Of 833,956 fits that were right, 4 are no longer valid. Each was at least 7 times the EDM goal above the minimum, and ends lower.
- All this costs 0.5 to 1.2 % more calls.

## Alternatives

Two-sided limits, 359,964 fits, all strategies, with and without gradient:

| | Wrong fits repaired, of 4,350 | Right fits lost, of 354,551 |
|---|---:|---:|
| **Check before accepting (this patch)** | 3,807 | 2 |
| Only report such a fit as invalid | 0, but 3,835 flagged | 1,459 |
| Line search of the seed (`NegativeG2LineSearch`), works only without a gradient | 1,885 | 1 |
| Check during the search, earlier experiment | 794 | 0 |
| The same, with wider steps | 2,574 | 25 |

The earlier experiment lost fits because it acted in the middle of the search, where HESSE would have helped the fit a moment later. Some of its losses were closer than 1e-6 to the minimum.

## Limited precision

`corpus_box.cxx`: 216,000 fits with limits in single precision, with noise or with constants up to 1e12. 174 wrong fits become right and 208 become invalid. 72 of 192,263 fits within 0.05 of the minimum become invalid on macOS, 62 on Linux. They end lower than before, but the precision does not allow the EDM goal there. The usual corpus has no limits and does not change in any bit.

## Run

Generate the inputs with `problems.py`, compile `box.cxx` and `corpus_box.cxx` against a standalone Minuit2, and compare with `compare.py` and `corpuscmp.py`. `real.py` and `small.py` need iminuit. Run everything with a memory limit.
