# Diagnostic replay on Linux x86-64

| Policy | Split | Faults diagnosed | False positives on controls | Controls edited | Numerical passes | Complete passes | FCN + grad | Model + Jacobian |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| plain | open | 4/4 | 0/2 | 0/2 | 6/6 | 6/6 | 513 + 41 | 555 + 42 |
| plain | holdout | 3/3 | 0/3 | 0/3 | 6/6 | 6/6 | 1492 + 167 | 1660 + 168 |
| plain | all | 7/7 | 0/5 | 0/5 | 12/12 | 12/12 | 2005 + 208 | 2215 + 210 |
| guided | open | 4/4 | 0/2 | 0/2 | 6/6 | 6/6 | 529 + 36 | 566 + 37 |
| guided | holdout | 3/3 | 0/3 | 0/3 | 6/6 | 6/6 | 1514 + 168 | 1682 + 168 |
| guided | all | 7/7 | 0/5 | 0/5 | 12/12 | 12/12 | 2043 + 204 | 2248 + 205 |

Paired totals across 12 cases that both policies passed.

| Policy | FCN | Gradient | Model | Jacobian |
|---|---:|---:|---:|---:|
| guided | 2043 | 204 | 2248 | 205 |
| plain | 2005 | 208 | 2215 | 210 |

The original column is already included in both totals. Difference is guided minus plain, measured in model and Jacobian calls combined.

| Split | Case | Original | Plain | Guided | Difference |
|---|---|---:|---:|---:|---:|
| open | fit_17 | 67 | 67 | 72 | +5 |
| open | fit_28 | 67 | 139 | 139 | +0 |
| open | fit_31 | 83 | 156 | 156 | +0 |
| open | fit_46 | 56 | 123 | 125 | +2 |
| open | fit_54 | 30 | 30 | 32 | +2 |
| open | fit_62 | 26 | 82 | 79 | -3 |
| holdout | fit_13 | 675 | 678 | 678 | +0 |
| holdout | fit_24 | 675 | 731 | 746 | +15 |
| holdout | fit_37 | 104 | 207 | 218 | +11 |
| holdout | fit_59 | 34 | 85 | 75 | -10 |
| holdout | fit_71 | 30 | 30 | 33 | +3 |
| holdout | fit_92 | 97 | 97 | 100 | +3 |
| Both passed | 12 | 1944 | 2425 | 2453 | +28 |
