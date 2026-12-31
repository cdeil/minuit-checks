# Blind policies on the same fits

Each [policy](policies) drives the [same methods](../../fit-cases/drive.py) under a shared callback budget. Pass requires a valid Minuit result and a fresh evaluation within the [case tolerance](../../fit-cases/README.md#cases-and-targets). SciPy can supply a start. Its result alone cannot pass. The first attempt must use the supplied start. Each later attempt starts with the same step sizes, limits and fixed parameters.

The first sample is macOS arm64 with Python 3.14.10. Other pass gives the count on Linux x86-64 with Python 3.14.8. Both use iminuit 2.34.0, NumPy 2.5.5 and SciPy 1.18.1. Flips counts changes in the set of passes across machines. The two platforms can differ in which calls they make.

Gain and loss are relative to one numerical MIGRAD pass on the same cases. Cap counts a case once if any attempt was interrupted by its local or total cap. An earlier fit can be retained. FCN includes residual-vector calls. Grad counts calls to an analytic gradient. Paired ratio is the median of total calls relative to one MIGRAD pass on the cases passed by both methods. Common calls gives the sum of FCN and Grad on the intersection of **all seven** pass sets at that budget. A separate score check is recorded for each selected feasible point.

## 300 calls per case

150 cases, 53 passed by all methods.

| Policy | Valid | Pass | Gain | Loss | Cap | FCN | Grad | Paired ratio | Common calls | Other pass | Flips |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| once | 92 | 61 | 0 | 0 | 57 | 27788 | 0 | 1.00 | 4161 | 61 | 0 |
| plain1 | 76 | 71 | 18 | 8 | 84 | 29281 | 711 | 1.12 | 4935 | 71 | 0 |
| plain2 | 78 | 74 | 20 | 7 | 72 | 28581 | 730 | 1.07 | 4399 | 73 | 1 |
| plain3 | 80 | 70 | 16 | 7 | 82 | 30693 | 719 | 1.22 | 5450 | 70 | 0 |
| guided1 | 75 | 70 | 17 | 8 | 80 | 28800 | 760 | 1.14 | 4764 | 70 | 0 |
| guided2 | 89 | 74 | 20 | 7 | 77 | 30511 | 619 | 1.24 | 5716 | 75 | 1 |
| guided3 | 79 | 72 | 18 | 7 | 72 | 28941 | 857 | 1.14 | 4720 | 72 | 0 |

## 1,500 calls per case

150 cases, 84 passed by all methods.

| Policy | Valid | Pass | Gain | Loss | Cap | FCN | Grad | Paired ratio | Common calls | Other pass | Flips |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| once | 124 | 85 | 0 | 0 | 22 | 65397 | 0 | 1.00 | 21363 | 85 | 0 |
| plain1 | 134 | 126 | 42 | 1 | 56 | 66119 | 1701 | 1.10 | 20990 | 127 | 1 |
| plain2 | 130 | 120 | 36 | 1 | 20 | 64132 | 1705 | 1.02 | 17606 | 121 | 1 |
| plain3 | 132 | 121 | 36 | 0 | 21 | 72500 | 1635 | 1.19 | 21402 | 121 | 0 |
| guided1 | 132 | 121 | 36 | 0 | 25 | 70592 | 1711 | 1.08 | 19425 | 122 | 1 |
| guided2 | 132 | 115 | 31 | 1 | 24 | 76569 | 1490 | 1.24 | 24299 | 115 | 0 |
| guided3 | 132 | 121 | 36 | 0 | 22 | 66359 | 1705 | 1.01 | 16706 | 122 | 1 |

## 10,000 calls per case

150 cases, 91 passed by all methods.

| Policy | Valid | Pass | Gain | Loss | Cap | FCN | Grad | Paired ratio | Common calls | Other pass | Flips |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| once | 131 | 91 | 0 | 0 | 10 | 185536 | 0 | 1.00 | 50696 | 91 | 0 |
| plain1 | 147 | 139 | 48 | 0 | 48 | 143532 | 3302 | 1.09 | 49955 | 140 | 1 |
| plain2 | 147 | 137 | 46 | 0 | 2 | 132733 | 3302 | 1.00 | 45086 | 138 | 1 |
| plain3 | 146 | 136 | 45 | 0 | 4 | 163125 | 3086 | 1.14 | 47972 | 136 | 0 |
| guided1 | 146 | 136 | 45 | 0 | 6 | 156500 | 3309 | 1.02 | 46151 | 138 | 2 |
| guided2 | 145 | 131 | 40 | 0 | 9 | 183664 | 3100 | 1.23 | 57805 | 131 | 0 |
| guided3 | 148 | 138 | 47 | 0 | 6 | 161781 | 3304 | 1.00 | 47134 | 139 | 1 |

## Individual budget and case pairs

Plain passes in 450 pairs were 336, 331, 327.

Guided passes in 450 pairs were 327, 320, 331.

The same objective appears at several budgets. Pairs are dependent.
