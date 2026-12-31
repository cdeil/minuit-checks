# Frozen recovery policies

Each row counts all three budgets for each case. Valid reports Minuit status. Pass also requires the independent target. Gains and losses compare the pass sets with one numerical MIGRAD pass. FCN includes residual vectors. Grad counts analytic gradients. Paired ratio is the median ratio of total calls on pairs passed by both methods. Other pass gives the Linux count. Flips counts differences in pass sets between machines. The remaining columns use macOS. [Protocol and interpretation](README.md)

## Main · 150 cases · 450 pairs

| Policy | Valid | Pass | Gain | Loss | FCN | Grad | Paired ratio | Other pass | Flips |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| once | 347 | 237 | 0 | 0 | 278721 | 0 | 1.000 | 237 | 0 |
| retry | 350 | 240 | 3 | 0 | 278952 | 0 | 1.000 | 240 | 0 |
| derivative | 373 | 258 | 23 | 2 | 218628 | 4991 | 1.000 | 260 | 6 |
| strict | 342 | 318 | 91 | 10 | 213815 | 5844 | 1.000 | 320 | 2 |
| first | 355 | 320 | 83 | 0 | 331658 | 78 | 1.414 | 320 | 0 |
| structured | 379 | 359 | 122 | 0 | 220775 | 3059 | 0.743 | 359 | 0 |
| plain1 | 357 | 336 | 108 | 9 | 238932 | 5714 | 1.100 | 338 | 2 |
| plain2 | 355 | 331 | 102 | 8 | 225446 | 5737 | 1.022 | 332 | 3 |
| plain3 | 358 | 327 | 97 | 7 | 266318 | 5440 | 1.196 | 327 | 0 |
| guided1 | 353 | 327 | 98 | 8 | 255892 | 5780 | 1.083 | 330 | 3 |
| guided2 | 366 | 320 | 91 | 8 | 290744 | 5209 | 1.227 | 321 | 1 |
| guided3 | 359 | 331 | 101 | 7 | 257081 | 5866 | 1.023 | 333 | 2 |

## Holdout · 89 cases · 267 pairs

| Policy | Valid | Pass | Gain | Loss | FCN | Grad | Paired ratio | Other pass | Flips |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| once | 220 | 185 | 0 | 0 | 96315 | 0 | 1.000 | 185 | 0 |
| retry | 223 | 188 | 3 | 0 | 104177 | 0 | 1.000 | 188 | 0 |
| derivative | 231 | 195 | 10 | 0 | 49694 | 2264 | 0.850 | 195 | 0 |
| strict | 235 | 211 | 26 | 0 | 38480 | 3666 | 0.959 | 211 | 0 |
| first | 223 | 206 | 21 | 0 | 121809 | 287 | 1.764 | 206 | 0 |
| structured | 237 | 210 | 28 | 3 | 57524 | 1418 | 0.946 | 210 | 0 |
| plain1 | 235 | 220 | 36 | 1 | 51616 | 3440 | 0.958 | 220 | 0 |
| plain2 | 235 | 217 | 32 | 0 | 59981 | 3577 | 0.959 | 217 | 0 |
| plain3 | 228 | 210 | 25 | 0 | 87772 | 3338 | 1.621 | 210 | 0 |
| guided1 | 232 | 217 | 33 | 1 | 43713 | 3607 | 0.958 | 217 | 0 |
| guided2 | 229 | 211 | 26 | 0 | 99651 | 3328 | 1.630 | 211 | 0 |
| guided3 | 234 | 216 | 31 | 0 | 55864 | 3587 | 1.000 | 216 | 0 |
