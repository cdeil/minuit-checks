| Policy | Split | Faults diagnosed | False positives on controls | Controls edited | Numerical passes | Complete passes | FCN + grad | Model + Jacobian |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| as_received | open | 0/4 | 0/2 | 0/2 | 3/6 | 2/6 | 276 + 21 | 297 + 21 |
| as_received | holdout | 0/3 | 0/3 | 0/3 | 3/6 | 3/6 | 1303 + 156 | 1459 + 156 |
| as_received | all | 0/7 | 0/5 | 0/5 | 6/12 | 5/12 | 1579 + 177 | 1756 + 177 |
| tight_hesse | open | 0/4 | 0/2 | 0/2 | 3/6 | 2/6 | 660 + 42 | 702 + 42 |
| tight_hesse | holdout | 0/3 | 0/3 | 0/3 | 3/6 | 3/6 | 2714 + 312 | 3026 + 312 |
| tight_hesse | all | 0/7 | 0/5 | 0/5 | 6/12 | 5/12 | 3374 + 354 | 3728 + 354 |
| chi2_reset | open | 0/4 | 2/2 | 2/2 | 0/6 | 0/6 | 511 + 40 | 551 + 40 |
| chi2_reset | holdout | 0/3 | 2/3 | 2/3 | 1/6 | 1/6 | 2546 + 312 | 2858 + 312 |
| chi2_reset | all | 0/7 | 4/5 | 4/5 | 1/12 | 1/12 | 3057 + 352 | 3409 + 352 |
| planted_fix | open | 4/4 | 0/2 | 0/2 | 6/6 | 6/6 | 481 + 34 | 515 + 34 |
| planted_fix | holdout | 3/3 | 0/3 | 0/3 | 6/6 | 6/6 | 1955 + 234 | 2189 + 234 |
| planted_fix | all | 7/7 | 0/5 | 0/5 | 12/12 | 12/12 | 2436 + 268 | 2704 + 268 |
| planted_quadratic | open | 4/4 | 0/2 | 0/2 | 6/6 | 6/6 | 401 + 26 | 427 + 26 |
| planted_quadratic | holdout | 3/3 | 0/3 | 0/3 | 6/6 | 6/6 | 1431 + 162 | 1593 + 162 |
| planted_quadratic | all | 7/7 | 0/5 | 0/5 | 12/12 | 12/12 | 1832 + 188 | 2020 + 188 |

Paired totals across 5 cases that both policies passed.

| Policy | FCN | Gradient | Model | Jacobian |
|---|---:|---:|---:|---:|
| as_received | 731 | 84 | 815 | 84 |
| tight_hesse | 1552 | 168 | 1720 | 168 |

Paired totals across 12 cases that both policies passed.

| Policy | FCN | Gradient | Model | Jacobian |
|---|---:|---:|---:|---:|
| planted_fix | 2436 | 268 | 2704 | 268 |
| planted_quadratic | 1832 | 188 | 2020 | 188 |
