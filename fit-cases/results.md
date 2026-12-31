# How often did each method reach the reference?

These are [standalone fit cases](README.md) with a 10,000-call budget unless indicated. Pass requires both a valid result and an independently rescored point within tolerance. A solver can be valid and miss a strict target. Cap counts interrupted attempts, even if an earlier result was retained. FCN includes full residual-vector evaluations. Grad counts separate analytical gradient calls. The totals include all attempts and exclude one independent score check per returned feasible point.

Gain and loss compare with a single MIGRAD pass on the same supported cases. Both counts the cases passed by both methods. Ratio is the median paired ratio of total calls (FCN + Grad) on that intersection. A ratio below one means fewer calls. Callback costs vary, so this is not a timing comparison.

## Main sample

| Method | Cases | Valid | Pass | Cap | FCN | Grad | Gain | Loss | Both | Ratio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| once | 110 | 101 | 62 | 4 | 89804 | 0 | 0 | 0 | 62 | 1.00 |
| default | 110 | 102 | 63 | 4 | 89881 | 0 | 1 | 0 | 62 | 1.00 |
| tight | 110 | 87 | 79 | 5 | 101533 | 0 | 22 | 5 | 57 | 1.10 |
| tight-gradient | 28 | 28 | 25 | 0 | 20778 | 1047 | 4 | 0 | 21 | 0.91 |
| simplex-only | 110 | 90 | 6 | 3 | 72528 | 0 | 0 | 56 | 6 | 0.80 |
| simplex | 110 | 99 | 62 | 6 | 116574 | 0 | 10 | 10 | 52 | 1.53 |
| repair | 110 | 106 | 67 | 4 | 93597 | 0 | 5 | 0 | 62 | 1.00 |
| starts | 110 | 103 | 72 | 8 | 232753 | 0 | 10 | 0 | 62 | 5.41 |
| gradient | 28 | 28 | 24 | 0 | 32278 | 922 | 3 | 0 | 21 | 0.89 |
| lbfgsb | 110 | 103 | 52 | 5 | 102660 | 0 | 13 | 23 | 39 | 0.65 |
| ls-seed | 87 | 86 | 83 | 1 | 64777 | 0 | 39 | 0 | 44 | 0.67 |
| least-squares | 87 | 84 | 83 | 1 | 28739 | 0 | 39 | 0 | 44 | 0.25 |

## NIST starts

| Method | Cases | Valid | Pass | Cap | FCN | Grad | Gain | Loss | Both | Ratio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| once | 54 | 51 | 23 | 0 | 13577 | 0 | 0 | 0 | 23 | 1.00 |
| default | 54 | 51 | 23 | 0 | 13577 | 0 | 0 | 0 | 23 | 1.00 |
| tight | 54 | 44 | 40 | 0 | 19894 | 0 | 17 | 0 | 23 | 1.08 |
| simplex-only | 54 | 46 | 3 | 0 | 10896 | 0 | 0 | 20 | 3 | 1.45 |
| simplex | 54 | 50 | 22 | 0 | 20442 | 0 | 3 | 4 | 19 | 1.80 |
| repair | 54 | 54 | 26 | 0 | 15877 | 0 | 3 | 0 | 23 | 1.00 |
| starts | 54 | 52 | 26 | 0 | 84981 | 0 | 3 | 0 | 23 | 7.20 |
| lbfgsb | 54 | 52 | 14 | 0 | 26107 | 0 | 4 | 13 | 10 | 1.23 |
| ls-seed | 54 | 54 | 52 | 0 | 14592 | 0 | 29 | 0 | 23 | 0.61 |
| least-squares | 54 | 52 | 52 | 0 | 11516 | 0 | 29 | 0 | 23 | 0.26 |

## Held-out generated samples

Four new problem seeds (7, 17, 73, 123) for each size and generated family. The restart seed remains 7.

| Method | Cases | Valid | Pass | Cap | FCN | Grad | Gain | Loss | Both | Ratio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| once | 80 | 64 | 60 | 12 | 187812 | 0 | 0 | 0 | 60 | 1.00 |
| default | 80 | 64 | 60 | 12 | 187812 | 0 | 0 | 0 | 60 | 1.00 |
| tight | 80 | 59 | 59 | 12 | 191683 | 0 | 3 | 4 | 56 | 1.05 |
| tight-gradient | 80 | 79 | 79 | 1 | 105625 | 4266 | 19 | 0 | 60 | 0.78 |
| simplex-only | 80 | 48 | 4 | 12 | 173758 | 0 | 0 | 56 | 4 | 0.61 |
| simplex | 80 | 66 | 60 | 14 | 240183 | 0 | 4 | 4 | 56 | 2.17 |
| repair | 80 | 68 | 64 | 12 | 193727 | 0 | 4 | 0 | 60 | 1.00 |
| ls-seed | 60 | 56 | 56 | 4 | 104378 | 0 | 12 | 0 | 44 | 0.82 |
| starts | 80 | 64 | 64 | 20 | 345833 | 0 | 4 | 0 | 60 | 5.02 |
| gradient | 80 | 78 | 77 | 2 | 122062 | 3835 | 17 | 0 | 60 | 0.70 |
| least-squares | 60 | 56 | 56 | 4 | 49296 | 0 | 12 | 0 | 44 | 0.19 |
| lbfgsb | 80 | 59 | 37 | 20 | 244797 | 0 | 8 | 31 | 29 | 0.64 |

## Budget sensitivity

### All cases at 1,000 calls

| Method | Cases | Valid | Pass | Cap | FCN | Grad | Gain | Loss | Both | Ratio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| once | 110 | 94 | 56 | 12 | 31541 | 0 | 0 | 0 | 56 | 1.00 |
| default | 110 | 95 | 57 | 12 | 31618 | 0 | 1 | 0 | 56 | 1.00 |
| tight | 110 | 81 | 73 | 13 | 40076 | 0 | 21 | 4 | 52 | 1.10 |
| tight-gradient | 28 | 24 | 21 | 4 | 7445 | 536 | 4 | 0 | 17 | 0.92 |
| simplex-only | 110 | 87 | 6 | 13 | 26871 | 0 | 0 | 50 | 6 | 0.80 |
| simplex | 110 | 86 | 51 | 19 | 40078 | 0 | 8 | 13 | 43 | 1.45 |
| repair | 110 | 95 | 57 | 15 | 32952 | 0 | 1 | 0 | 56 | 1.00 |
| starts | 110 | 95 | 64 | 57 | 80218 | 0 | 8 | 0 | 56 | 4.98 |
| gradient | 28 | 24 | 21 | 4 | 7794 | 416 | 4 | 0 | 17 | 0.90 |
| lbfgsb | 110 | 91 | 46 | 18 | 33885 | 0 | 13 | 23 | 33 | 0.65 |
| ls-seed | 87 | 78 | 77 | 9 | 25426 | 0 | 38 | 0 | 39 | 0.68 |
| least-squares | 87 | 82 | 81 | 4 | 16849 | 0 | 42 | 0 | 39 | 0.26 |

### 100 parameters at 10,000 calls

| Method | Cases | Valid | Pass | Cap | FCN | Grad | Gain | Loss | Both | Ratio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| once | 7 | 3 | 2 | 4 | 60291 | 0 | 0 | 0 | 2 | 1.00 |
| default | 7 | 3 | 2 | 4 | 60291 | 0 | 0 | 0 | 2 | 1.00 |
| tight | 7 | 2 | 2 | 5 | 62309 | 0 | 0 | 0 | 2 | 1.00 |
| tight-gradient | 4 | 4 | 4 | 0 | 17150 | 694 | 3 | 0 | 1 | 1.00 |
| simplex-only | 7 | 1 | 0 | 3 | 47210 | 0 | 0 | 2 | 0 | — |
| simplex | 7 | 1 | 1 | 6 | 67834 | 0 | 0 | 1 | 1 | 1.27 |
| repair | 7 | 3 | 2 | 4 | 60291 | 0 | 0 | 0 | 2 | 1.00 |
| starts | 7 | 3 | 2 | 7 | 70000 | 0 | 0 | 0 | 2 | 1.62 |
| gradient | 4 | 4 | 3 | 0 | 28367 | 623 | 2 | 0 | 1 | 1.00 |
| lbfgsb | 7 | 4 | 3 | 3 | 42322 | 0 | 2 | 1 | 1 | 0.08 |
| ls-seed | 6 | 5 | 5 | 1 | 43582 | 0 | 3 | 0 | 2 | 1.02 |
| least-squares | 6 | 5 | 5 | 1 | 14343 | 0 | 3 | 0 | 2 | 0.07 |

### Same cases at 50,000 calls

| Method | Cases | Valid | Pass | Cap | FCN | Grad | Gain | Loss | Both | Ratio |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| once | 7 | 6 | 4 | 1 | 120025 | 0 | 0 | 0 | 4 | 1.00 |
| default | 7 | 6 | 4 | 1 | 120025 | 0 | 0 | 0 | 4 | 1.00 |
| tight | 7 | 5 | 4 | 1 | 151388 | 0 | 1 | 1 | 3 | 1.00 |
| simplex-only | 7 | 2 | 0 | 2 | 138786 | 0 | 0 | 4 | 0 | — |
| simplex | 7 | 5 | 3 | 2 | 189459 | 0 | 0 | 1 | 3 | 1.27 |
| repair | 7 | 6 | 4 | 1 | 120025 | 0 | 0 | 0 | 4 | 1.00 |
| ls-seed | 6 | 6 | 6 | 0 | 60330 | 0 | 3 | 0 | 3 | 1.02 |
| starts | 7 | 6 | 5 | 5 | 325510 | 0 | 1 | 0 | 4 | 4.41 |
| least-squares | 6 | 6 | 6 | 0 | 24942 | 0 | 3 | 0 | 3 | 0.05 |
| lbfgsb | 7 | 4 | 3 | 0 | 57570 | 0 | 2 | 3 | 1 | 0.08 |
| tight-gradient | 4 | 4 | 4 | 0 | 17150 | 694 | 1 | 0 | 3 | 0.50 |
| gradient | 4 | 4 | 3 | 0 | 28367 | 623 | 0 | 0 | 3 | 0.49 |

## Restart sensitivity

The initial point is fixed. Each row uses four extra stratified starts. All attempts count.

| Restart seed | Pass | Gain | Loss | FCN | Ratio |
|---|---:|---:|---:|---:|---:|
| 1 | 73 | 11 | 0 | 238790 | 5.42 |
| 2 | 75 | 13 | 0 | 245223 | 5.43 |
| 3 | 76 | 14 | 0 | 242694 | 5.33 |
| 4 | 74 | 12 | 0 | 237727 | 5.52 |
| 5 | 75 | 13 | 0 | 236274 | 5.34 |
| 6 | 73 | 11 | 0 | 237612 | 5.72 |
| 7 | 72 | 10 | 0 | 232753 | 5.41 |
| 8 | 74 | 12 | 0 | 236662 | 5.57 |
| 9 | 74 | 12 | 0 | 237619 | 5.72 |
| 10 | 75 | 13 | 0 | 242324 | 5.47 |
| 11 | 72 | 10 | 0 | 238985 | 5.58 |
| 12 | 74 | 12 | 0 | 235411 | 5.25 |

Only the following cases changed outcome across these 12 restart seeds.

| Case | Passing seeds out of 12 |
|---|---:|
| minpack/box | 10 |
| nist/Hahn1/1 | 5 |
| nist/Kirby2/1 | 10 |
| nist/Misra1a/1 | 5 |
| nist/Misra1a/2 | 6 |
| nist/Misra1b/1 | 2 |
| nist/Misra1b/2 | 3 |
| nist/Misra1c/2 | 4 |
| nist/Misra1d/1 | 2 |
| nist/Misra1d/2 | 2 |
| tilted_himmelblau | 10 |

## Replays of the main sample

Compare each method with its own macOS arm64 result using iminuit 2.34.0. Count differs records a change in FCN + Grad. The generated inputs can differ in floating-point rounding across platforms.

| Comparison | Pass | Gain | Loss | Count differs |
|---|---:|---:|---:|---:|
| Linux x86-64 / once | 62 | 0 | 0 | 7 |
| Linux x86-64 / default | 63 | 0 | 0 | 7 |
| Linux x86-64 / tight | 79 | 0 | 0 | 23 |
| Linux x86-64 / tight-gradient | 25 | 0 | 0 | 7 |
| Linux x86-64 / simplex-only | 6 | 0 | 0 | 4 |
| Linux x86-64 / simplex | 60 | 0 | 2 | 10 |
| Linux x86-64 / repair | 67 | 0 | 0 | 7 |
| Linux x86-64 / starts | 71 | 0 | 1 | 31 |
| Linux x86-64 / gradient | 25 | 1 | 0 | 5 |
| Linux x86-64 / lbfgsb | 50 | 0 | 2 | 34 |
| Linux x86-64 / ls-seed | 83 | 0 | 0 | 22 |
| Linux x86-64 / least-squares | 83 | 0 | 0 | 7 |
| ROOT master / once | 62 | 0 | 0 | 1 |
| ROOT master / default | 63 | 0 | 0 | 1 |
| ROOT master / tight | 79 | 0 | 0 | 1 |
| ROOT master / tight-gradient | 25 | 0 | 0 | 2 |
| ROOT master / simplex-only | 6 | 0 | 0 | 0 |
| ROOT master / simplex | 62 | 0 | 0 | 0 |
| ROOT master / repair | 67 | 0 | 0 | 1 |
| ROOT master / starts | 72 | 0 | 0 | 1 |
| ROOT master / gradient | 24 | 0 | 0 | 2 |
| ROOT master / lbfgsb | 52 | 0 | 0 | 0 |
| ROOT master / ls-seed | 83 | 0 | 0 | 0 |
| ROOT master / least-squares | 83 | 0 | 0 | 0 |
