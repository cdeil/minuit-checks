# Results by method and dimension

iminuit 2.34.0 with NumPy 2.5.5 and SciPy 1.18.1. A single number means that macOS arm64 and Linux x86-64 agree. Otherwise the first is macOS and the second Linux. The [README](README.md) defines the columns. This file is written by `summarize.py`.

## Every method on the cases with a minimum

| Method | found | found, not valid | wrong, valid and accurate | wrong, valid | failed | Call ratio | All calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| default | 87 / 86 | 7 | 11 | 2 | 10 / 11 | 1.00 | 503569 / 511829 |
| once | 81 / 82 | 9 / 7 | 11 | 2 | 14 / 15 | 1.00 | 243493 / 253814 |
| strategy-0 | 84 | 2 | 2 / 1 | 18 | 11 / 12 | 0.63 / 0.64 | 378597 / 371220 |
| strategy-2 | 89 | 4 | 10 | 2 / 1 | 12 / 13 | 1.27 / 1.31 | 533402 / 575909 |
| tolerance | 87 / 88 | 6 | 11 | 0 | 13 / 12 | 1.03 | 540021 / 570928 |
| gradient | 95 / 96 | 6 | 10 | 2 | 4 / 3 | 0.90 / 0.89 | 351906 / 354028 |
| gradient-0 | 92 / 91 | 0 | 2 | 19 / 20 | 4 | 0.32 / 0.33 | 216301 / 197390 |
| simplex-first | 90 | 2 / 4 | 11 / 10 | 4 / 3 | 10 | 1.74 / 1.77 | 1010639 / 1021427 |
| scipy | 73 / 72 | 1 / 2 | 11 | 2 / 1 | 30 / 31 | 1.11 / 1.12 | 506268 / 477266 |
| scipy-gradient | 90 | 10 | 11 | 0 | 6 | 0.78 / 0.80 | 128198 / 127411 |
| curvature-steps | 88 | 6 / 7 | 10 | 2 / 0 | 11 / 12 | 1.10 | 502510 / 505702 |
| precision | 88 / 89 | 11 / 9 | 11 / 12 | 1 | 6 | 1.06 / 1.07 | 504750 / 508631 |
| checked | 96 / 97 | 9 / 5 | 10 | 2 / 3 | 0 / 2 | 1.65 / 1.67 | 550003 / 589701 |

## By dimension

| Parameters | Method | found | found, not valid | wrong, valid and accurate | wrong, valid | failed | Median calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 (17) | default | 12 | 1 | 4 | 0 | 0 | 23 |
| 1 (17) | once | 11 | 1 | 4 | 0 | 1 | 23 |
| 1 (17) | strategy-0 | 12 | 1 | 0 | 4 | 0 | 17 |
| 1 (17) | strategy-2 | 13 | 0 | 4 | 0 | 0 | 29 |
| 1 (17) | tolerance | 12 | 1 | 4 | 0 | 0 | 27 / 24 |
| 1 (17) | gradient | 12 | 1 | 4 | 0 | 0 | 22 |
| 1 (17) | gradient-0 | 13 | 0 | 0 | 4 | 0 | 12 |
| 1 (17) | simplex-first | 13 | 0 | 4 | 0 | 0 | 32 |
| 1 (17) | scipy | 9 | 0 | 4 | 0 | 4 | 23 |
| 1 (17) | scipy-gradient | 12 | 1 | 4 | 0 | 0 | 21 |
| 1 (17) | curvature-steps | 13 | 0 | 3 | 0 | 1 | 26 / 28 |
| 1 (17) | precision | 13 | 0 | 4 | 0 | 0 | 32 |
| 1 (17) | checked | 13 | 0 | 4 | 0 | 0 | 39 |
| 2 (21) | default | 17 | 1 | 3 / 2 | 0 | 0 / 1 | 53 / 49 |
| 2 (21) | once | 15 / 16 | 2 / 1 | 3 / 2 | 0 | 1 / 2 | 49 / 46 |
| 2 (21) | strategy-0 | 16 | 1 | 0 | 4 | 0 | 36 |
| 2 (21) | strategy-2 | 17 | 0 | 2 | 0 | 2 | 65 |
| 2 (21) | tolerance | 17 | 0 | 2 | 0 | 2 | 55 |
| 2 (21) | gradient | 18 / 19 | 1 / 0 | 2 | 0 | 0 | 43 / 45 |
| 2 (21) | gradient-0 | 17 | 0 | 0 | 4 | 0 | 20 |
| 2 (21) | simplex-first | 18 | 1 | 2 | 0 | 0 | 73 / 75 |
| 2 (21) | scipy | 14 | 0 | 2 | 0 | 5 | 54 |
| 2 (21) | scipy-gradient | 17 | 1 | 2 | 0 | 1 | 40 |
| 2 (21) | curvature-steps | 17 / 18 | 1 | 3 / 2 | 0 | 0 | 60 / 59 |
| 2 (21) | precision | 17 / 18 | 2 / 1 | 2 | 0 | 0 | 62 / 55 |
| 2 (21) | checked | 18 / 19 | 1 / 0 | 2 | 0 | 0 | 78 / 72 |
| 3 (22) | default | 17 | 1 | 2 / 3 | 0 | 2 / 1 | 72 |
| 3 (22) | once | 16 | 1 | 2 / 3 | 0 | 3 / 2 | 66 |
| 3 (22) | strategy-0 | 15 | 0 | 0 | 5 | 2 | 44 |
| 3 (22) | strategy-2 | 17 | 0 | 2 | 0 | 3 | 87 / 90 |
| 3 (22) | tolerance | 16 / 17 | 1 / 0 | 2 / 3 | 0 | 3 / 2 | 78 |
| 3 (22) | gradient | 18 | 1 | 2 | 0 / 1 | 1 / 0 | 57 |
| 3 (22) | gradient-0 | 16 | 0 | 0 | 5 | 1 | 24 |
| 3 (22) | simplex-first | 18 | 0 | 2 | 1 | 1 | 120 / 125 |
| 3 (22) | scipy | 14 | 0 | 3 | 0 | 5 | 97 |
| 3 (22) | scipy-gradient | 17 | 1 | 3 | 0 | 1 | 52 / 54 |
| 3 (22) | curvature-steps | 17 | 1 | 3 / 2 | 0 | 1 / 2 | 82 |
| 3 (22) | precision | 17 / 18 | 2 / 1 | 2 / 3 | 0 | 1 / 0 | 82 / 78 |
| 3 (22) | checked | 19 | 1 / 0 | 2 | 0 / 1 | 0 | 111 / 110 |
| 10 (21) | default | 16 / 15 | 0 / 1 | 2 | 0 | 3 | 394 |
| 10 (21) | once | 15 | 1 | 2 | 0 | 3 | 273 |
| 10 (21) | strategy-0 | 15 | 0 | 0 | 3 | 3 | 177 |
| 10 (21) | strategy-2 | 15 | 1 | 1 | 0 | 4 | 446 |
| 10 (21) | tolerance | 15 | 1 | 2 | 0 | 3 | 332 |
| 10 (21) | gradient | 18 / 17 | 0 / 1 | 2 | 0 | 1 | 204 |
| 10 (21) | gradient-0 | 16 | 0 | 0 | 4 | 1 | 53 |
| 10 (21) | simplex-first | 17 / 16 | 0 / 2 | 1 | 1 / 0 | 2 | 726 / 749 |
| 10 (21) | scipy | 13 | 1 | 2 | 0 | 5 | 425 / 480 |
| 10 (21) | scipy-gradient | 16 | 2 | 2 | 0 | 1 | 182 / 178 |
| 10 (21) | curvature-steps | 16 / 15 | 0 / 1 | 1 | 0 | 4 | 409 |
| 10 (21) | precision | 16 / 15 | 1 / 2 | 2 | 0 | 2 | 403 |
| 10 (21) | checked | 17 / 16 | 2 | 2 | 0 | 0 / 1 | 509 |
| 20 (18) | default | 12 | 2 | 0 | 1 | 3 | 658 |
| 20 (18) | once | 12 | 2 | 0 | 1 | 3 | 566 |
| 20 (18) | strategy-0 | 13 | 0 | 1 / 0 | 1 | 3 / 4 | 316 / 314 |
| 20 (18) | strategy-2 | 13 | 2 | 0 | 1 | 2 | 1085 |
| 20 (18) | tolerance | 13 | 2 | 0 | 0 | 3 | 1018 / 994 |
| 20 (18) | gradient | 14 | 2 | 0 | 1 | 1 | 464 |
| 20 (18) | gradient-0 | 15 / 14 | 0 | 1 | 1 / 2 | 1 | 92 |
| 20 (18) | simplex-first | 13 | 1 | 1 / 0 | 0 / 1 | 3 | 3205 |
| 20 (18) | scipy | 12 | 0 | 0 | 1 | 5 | 1380 / 1240 |
| 20 (18) | scipy-gradient | 15 | 2 | 0 | 0 | 1 | 416 / 412 |
| 20 (18) | curvature-steps | 12 | 2 | 0 / 1 | 1 / 0 | 3 | 692 |
| 20 (18) | precision | 12 | 3 | 1 | 0 | 2 | 666 |
| 20 (18) | checked | 14 / 15 | 3 / 2 | 0 | 1 | 0 | 1150 / 1148 |
| 100 (18) | default | 13 | 2 / 1 | 0 | 1 | 2 / 3 | 7472 |
| 100 (18) | once | 12 | 2 / 1 | 0 | 1 | 3 / 4 | 6980 / 7019 |
| 100 (18) | strategy-0 | 13 | 0 | 1 | 1 | 3 | 1762 / 1862 |
| 100 (18) | strategy-2 | 14 | 1 | 1 | 1 / 0 | 1 / 2 | 14978 |
| 100 (18) | tolerance | 14 | 1 / 2 | 1 / 0 | 0 | 2 | 11652 |
| 100 (18) | gradient | 15 / 16 | 1 | 0 | 1 / 0 | 1 | 6230 / 6268 |
| 100 (18) | gradient-0 | 15 | 0 | 1 | 1 | 1 | 418 / 416 |
| 100 (18) | simplex-first | 11 / 12 | 0 | 1 | 2 / 1 | 4 | 48711 / 52088 |
| 100 (18) | scipy | 11 / 10 | 0 / 1 | 0 | 1 / 0 | 6 / 7 | 13788 / 12987 |
| 100 (18) | scipy-gradient | 13 | 3 | 0 | 0 | 2 | 5986 |
| 100 (18) | curvature-steps | 13 | 2 | 0 / 1 | 1 / 0 | 2 | 7574 |
| 100 (18) | precision | 13 | 3 / 2 | 0 | 1 | 1 / 2 | 7482 |
| 100 (18) | checked | 15 | 2 / 1 | 0 | 1 | 0 / 1 | 17058 / 15248 |

## Continuing from the default fit

| Follow-up | Used when the first fit is | Fits gained | Lost | Lost if the better of the two is kept | Errors gained | Errors lost | Extra calls |
|---|---:|---:|---:|---:|---:|---:|---:|
| then-again | always | 9 / 8 | 0 | 0 | 3 / 2 | 0 | 16% / 18% |
| then-again | not valid or not accurate | 9 / 8 | 0 | 0 | 3 / 2 | 0 | 13% / 14% |
| then-again | not valid | 8 / 7 | 0 | 0 | 3 / 2 | 0 | 8% / 10% |
| then-hesse | always | 4 | 0 | 0 | 2 | 0 | 20% |
| then-hesse | not valid or not accurate | 4 | 0 | 0 | 0 | 0 | 7% |
| then-hesse | not valid | 4 | 0 | 0 | 0 | 0 | 4% |
| then-hesse-migrad | always | 7 / 6 | 0 | 0 | 4 / 2 | 0 | 34% / 36% |
| then-hesse-migrad | not valid or not accurate | 7 / 6 | 0 | 0 | 2 / 0 | 0 | 19% / 21% |
| then-hesse-migrad | not valid | 7 / 6 | 0 | 0 | 2 / 0 | 0 | 12% / 13% |
| then-strategy-2 | always | 5 | 1 / 0 | 0 | 4 / 2 | 1 | 49% |
| then-strategy-2 | not valid or not accurate | 5 | 0 | 0 | 2 / 0 | 0 | 32% / 33% |
| then-strategy-2 | not valid | 4 | 0 | 0 | 2 / 0 | 0 | 28% / 29% |
| then-simplex | always | 5 | 0 | 0 | 5 / 4 | 0 / 2 | 50% / 49% |
| then-simplex | not valid or not accurate | 5 | 0 | 0 | 3 / 2 | 0 | 33% |
| then-simplex | not valid | 5 | 0 | 0 | 3 / 2 | 0 | 28% |
| then-tolerance | always | 7 | 1 / 0 | 0 | 4 / 3 | 0 | 27% |
| then-tolerance | not valid or not accurate | 7 | 0 | 0 | 4 / 3 | 0 | 23% |
| then-tolerance | not valid | 5 | 0 | 0 | 4 / 3 | 0 | 18% |
| then-steps | always | 4 | 0 | 0 | 4 / 3 | 0 / 2 | 48% |
| then-steps | not valid or not accurate | 4 | 0 | 0 | 2 / 1 | 0 | 31% / 32% |
| then-steps | not valid | 4 | 0 | 0 | 2 / 1 | 0 | 27% / 28% |
| then-rescale | always | 6 / 2 | 0 | 0 | 8 | 2 / 0 | 31% |
| then-rescale | not valid or not accurate | 6 / 2 | 0 | 0 | 6 | 0 | 20% / 21% |
| then-rescale | not valid | 5 / 1 | 0 | 0 | 0 | 0 | 17% / 18% |
| then-precision | always | 6 / 7 | 0 | 0 | 8 / 7 | 0 | 19% / 18% |
| then-precision | not valid or not accurate | 5 / 7 | 0 | 0 | 5 / 7 | 0 | 17% |
| then-precision | not valid | 5 / 7 | 0 | 0 | 5 / 7 | 0 | 16% |
| then-scipy | always | 7 / 8 | 0 | 0 | 5 / 4 | 7 | 34% / 39% |
| then-scipy | not valid or not accurate | 7 / 8 | 0 | 0 | 1 / 2 | 0 | 14% / 18% |
| then-scipy | not valid | 7 / 8 | 0 | 0 | 1 / 2 | 0 | 9% / 10% |
| then-starts | always | 11 / 9 | 3 | 0 | 7 | 1 / 0 | 190% / 187% |
| then-starts | not valid or not accurate | 6 / 4 | 1 | 0 | 1 | 0 | 64% / 63% |
| then-starts | not valid | 5 / 4 | 0 | 0 | 1 | 0 | 42% |

## Reported errors at a correct minimum

| Method | Regular fits | All errors within 10% | Off, flagged accurate | Off, flagged |
|---|---:|---:|---:|---:|
| default | 81 / 80 | 71 / 72 | 4 / 2 | 6 |
| once | 75 / 76 | 68 / 69 | 2 | 5 |
| strategy-0 | 78 | 48 | 4 | 26 |
| strategy-2 | 83 | 73 | 4 | 6 |
| tolerance | 81 / 82 | 68 / 70 | 5 / 4 | 8 |
| gradient | 89 / 90 | 71 | 9 / 11 | 9 / 8 |
| gradient-0 | 86 / 85 | 54 / 53 | 6 | 26 |
| simplex-first | 84 | 70 / 72 | 9 / 8 | 5 / 4 |
| scipy | 67 / 66 | 48 / 47 | 14 | 5 |
| scipy-gradient | 84 | 63 | 14 | 7 |
| curvature-steps | 82 | 71 | 4 / 5 | 7 / 6 |
| precision | 82 / 83 | 72 / 74 | 4 / 3 | 6 |
| checked | 90 / 91 | 87 / 89 | 3 / 2 | 0 |
| then-again | 90 / 88 | 74 | 14 / 12 | 2 |
| then-hesse | 85 / 84 | 73 / 74 | 7 / 4 | 5 / 6 |
| then-hesse-migrad | 88 / 86 | 75 / 74 | 12 / 11 | 1 |
| then-strategy-2 | 85 | 74 / 73 | 4 / 5 | 7 |
| then-simplex | 86 / 85 | 76 / 74 | 4 / 5 | 6 |
| then-tolerance | 87 | 75 | 9 | 3 |
| then-steps | 85 / 84 | 75 / 73 | 3 / 5 | 7 / 6 |
| then-rescale | 87 / 82 | 77 / 80 | 7 / 1 | 3 / 1 |
| then-precision | 87 | 79 | 2 | 6 |
| then-scipy | 88 | 69 | 13 | 6 |
| then-starts | 90 / 87 | 77 / 79 | 7 / 3 | 6 / 5 |

## MINOS and contours at a correct minimum

| Method | Endpoints | Right | Wrong but valid | Not valid | Contours | Right | Empty |
|---|---:|---:|---:|---:|---:|---:|---:|
| default | 324 / 320 | 303 / 299 | 0 | 21 | 62 / 61 | 56 | 5 / 4 |
| strategy-2 | 330 / 326 | 300 / 298 | 0 | 30 / 28 | 62 | 55 | 5 |
| gradient | 356 / 360 | 322 / 323 | 0 | 34 / 37 | 68 | 58 / 59 | 10 / 9 |

## Rise after one reported error

| System | Valid default fits | Fits | Not accurate | Rise off by 10 | Either |
|---|---:|---:|---:|---:|---:|
| macOS | Right minimum, errors within 10% | 71 | 0 | 0 | 0 |
| macOS | Right minimum, vanishing Hessian | 6 | 1 | 6 | 6 |
| macOS | Right minimum, errors off | 10 | 6 | 5 | 6 |
| macOS | Wrong minimum or none | 18 | 4 | 8 | 8 |
| Linux | Right minimum, errors within 10% | 72 | 0 | 0 | 0 |
| Linux | Right minimum, vanishing Hessian | 6 | 1 | 6 | 6 |
| Linux | Right minimum, errors off | 8 | 6 | 5 | 6 |
| Linux | Wrong minimum or none | 18 | 4 | 8 | 8 |

## Objectives that return NaN

| Case | Method | Outcome | Calls | Calls at NaN |
|---|---:|---:|---:|---:|
| nonfinite/1 | once | failed | 32 | 20 |
| nonfinite/1 | default | found | 363 | 120 |
| nonfinite/1 | domain-limits | found | 37 | 0 |
| nonfinite/1 | return-inf | found | 138 | 72 |
| nonfinite/2 | once | failed | 41 | 20 |
| nonfinite/2 | default | found | 509 | 157 |
| nonfinite/2 | domain-limits | found | 71 | 0 |
| nonfinite/2 | return-inf | found | 201 | 90 |
| nonfinite/3 | once | failed | 51 | 20 |
| nonfinite/3 | default | found | 2511 | 794 |
| nonfinite/3 | domain-limits | found | 122 | 0 |
| nonfinite/3 | return-inf | found | 239 | 72 |
| nonfinite/10 | once | failed | 149 | 20 |
| nonfinite/10 | default | failed | 7897 | 2328 |
| nonfinite/10 | domain-limits | found | 712 | 0 |
| nonfinite/10 | return-inf | found | 763 | 126 |
| nonfinite/20 | once | failed | 374 | 20 |
| nonfinite/20 | default | failed | 19763 | 5592 |
| nonfinite/20 | domain-limits | found | 1958 | 0 |
| nonfinite/20 | return-inf | found | 1978 | 178 |
| nonfinite/100 | once | failed | 5774 | 20 |
| nonfinite/100 | default | failed | 100000 | 27427 |
| nonfinite/100 | domain-limits | found | 33608 / 34036 | 0 |
| nonfinite/100 | return-inf | found | 22523 | 324 |

## The checked sequence on the 449 older cases

| Variant | Reached | Gained | Lost | Valid, target missed | Call ratio | All calls |
|---|---:|---:|---:|---:|---:|---:|
| default | 297 / 300 | 0 | 0 | 135 / 132 | 1.00 | 875843 / 879828 |
| inf | 297 / 300 | 0 | 0 | 135 / 132 | 1.00 | 875535 / 879531 |
| noise | 297 / 300 | 0 | 0 | 135 / 132 | 1.09 | 879949 / 883931 |
| again | 300 / 304 | 3 / 4 | 0 | 141 / 137 | 1.00 | 1001896 / 1006352 |
| twice | 347 / 350 | 52 / 53 | 2 / 3 | 94 / 91 | 1.22 / 1.21 | 1077373 / 1082061 |
| hesse | 297 / 300 | 0 | 0 | 131 / 128 | 1.20 | 1123957 / 1127982 |
| rise | 318 / 322 | 21 / 22 | 0 | 114 / 110 | 1.05 | 964407 / 968924 |
| checked | 321 / 325 | 24 / 25 | 0 | 115 / 111 | 1.40 | 1343544 / 1347394 |

## Outcomes that differ between the machines

| Case | Method | macOS arm64 | Linux x86-64 | Calls |
|---|---:|---:|---:|---:|
| correlated/20 | simplex-first | wrong, valid and accurate | wrong, valid | 4639 / 4637 |
| correlated/20 | curvature-steps | wrong, valid | wrong, valid and accurate | 557 / 555 |
| correlated/20 | then-hesse-migrad | wrong, valid and accurate | wrong, valid | 1211 / 1207 |
| correlated/20 | then-simplex | wrong, valid and accurate | wrong, valid | 1137 / 1135 |
| correlated/20 | then-steps | wrong, valid | wrong, valid and accurate | 956 |
| correlated/20 | then-starts | found | wrong, valid | 3402 / 2552 |
| correlated/100 | gradient | wrong, valid | found | 6290 / 12043 |
| correlated/100 | simplex-first | wrong, valid | wrong, valid and accurate | 66523 |
| correlated/100 | scipy | wrong, valid | failed | 55647 / 39397 |
| correlated/100 | curvature-steps | wrong, valid | wrong, valid and accurate | 6945 / 6927 |
| correlated/100 | then-steps | wrong, valid and accurate | wrong, valid | 12947 / 12855 |
| correlated/100 | then-scipy | wrong, valid | failed | 14597 / 27830 |
| correlated/100 | then-starts | wrong, valid | wrong, valid and accurate | 33757 / 33739 |
| logistic/100 | scipy | found | found, not valid | 78618 / 68512 |
| twist/2 | then-rescale | found | found, not valid | 572 / 544 |
| twist/10 | simplex-first | failed | found, not valid | 2580 / 2531 |
| twist/10 | checked | found, not valid | failed | 3501 / 3947 |
| twist/10 | then-again | found, not valid | failed | 3492 / 3938 |
| twist/10 | then-strategy-2 | found, not valid | failed | 3887 / 3932 |
| twist/10 | then-tolerance | found, not valid | failed | 3926 / 3421 |
| twist/10 | then-rescale | found | found, not valid | 3338 / 3626 |
| twist/20 | gradient-0 | found | wrong, valid | 4176 / 818 |
| twist/20 | checked | found, not valid | found | 9800 / 10408 |
| twist/20 | then-again | found, not valid | found | 9791 / 9691 |
| twist/20 | then-simplex | found, not valid | failed | 10566 / 9918 |
| twist/20 | then-tolerance | found, not valid | found | 9665 / 9876 |
| twist/20 | then-rescale | found | found, not valid | 9578 / 9796 |
| twist/100 | default | found, not valid | failed | 65462 / 70455 |
| twist/100 | once | found, not valid | failed | 65462 / 70455 |
| twist/100 | tolerance | wrong, valid and accurate | found, not valid | 43267 / 72484 |
| twist/100 | precision | found, not valid | failed | 65471 / 70464 |
| twist/100 | then-hesse | found | failed | 70813 / 75806 |
| twist/100 | then-rescale | found, not valid | failed | 65462 / 70455 |
| twist/100 | then-precision | found, not valid | failed | 65471 / 70464 |
| templates/20 | strategy-0 | wrong, valid and accurate | failed | 3934 / 4242 |
| templates/100 | simplex-first | wrong, valid and accurate | found | 41585 / 44884 |
| noisy/2 | default | wrong, valid and accurate | failed | 82 / 331 |
| noisy/2 | once | wrong, valid and accurate | failed | 82 / 95 |
| noisy/2 | gradient | found, not valid | found | 501 / 110 |
| noisy/2 | curvature-steps | wrong, valid and accurate | found | 111 / 122 |
| noisy/2 | precision | found, not valid | found | 511 / 51 |
| noisy/2 | checked | found, not valid | found | 981 / 69 |
| noisy/2 | then-hesse | wrong, valid and accurate | failed | 96 / 345 |
| noisy/2 | then-strategy-2 | wrong, valid and accurate | failed | 129 / 596 |
| noisy/2 | then-simplex | wrong, valid and accurate | failed | 117 / 608 |
| noisy/2 | then-tolerance | wrong, valid and accurate | failed | 88 / 576 |
| noisy/3 | curvature-steps | wrong, valid and accurate | failed | 188 / 514 |
| noisy/3 | precision | found, not valid | found | 669 / 79 |
| noisy/3 | checked | found, not valid | found | 1287 / 115 |
| noisy/3 | then-again | failed | wrong, valid and accurate | 1124 / 538 |
| noisy/3 | then-hesse | wrong, valid | failed | 583 / 550 |
| noisy/3 | then-steps | found, not valid | failed | 1118 / 986 |
| noisy/3 | then-rescale | failed | wrong, valid | 563 / 579 |
| noisy/10 | gradient | found | found, not valid | 1077 / 1631 |
| noisy/10 | simplex-first | wrong, valid | failed | 616 / 1687 |
| noisy/10 | then-again | failed | wrong, valid and accurate | 2751 / 1513 |
| noisy/10 | then-hesse-migrad | failed | wrong, valid and accurate | 2851 / 1615 |
| noisy/10 | then-simplex | failed | wrong, valid | 2912 / 1792 |
| noisy/10 | then-tolerance | failed | wrong, valid and accurate | 2767 / 1513 |
| noisy/100 | strategy-2 | wrong, valid | failed | 25636 / 61079 |
| noisy/100 | checked | found, not valid | failed | 63133 / 100000 |
| single/2 | once | found, not valid | found | 66 / 44 |
| single/3 | tolerance | found, not valid | found | 613 / 459 |
| single/3 | then-strategy-2 | found, not valid | found | 641 / 215 |
| single/10 | default | found | found, not valid | 1729 / 1717 |
| single/10 | simplex-first | found | found, not valid | 1460 / 3834 |
| single/10 | curvature-steps | found | found, not valid | 1115 / 2534 |
| single/10 | precision | found | found, not valid | 1738 / 1726 |
| single/10 | checked | found | found, not valid | 1848 / 3646 |
| single/10 | then-again | found | found, not valid | 1753 / 3637 |
| single/10 | then-hesse | found | found, not valid | 1819 / 1823 |
| single/10 | then-hesse-migrad | found | found, not valid | 1843 / 3405 |
| single/10 | then-strategy-2 | found | found, not valid | 3541 / 4513 |
| single/10 | then-simplex | found | found, not valid | 2651 / 4217 |
| single/10 | then-steps | found | found, not valid | 3930 / 4922 |
| single/10 | then-rescale | found | found, not valid | 2614 / 3694 |
| single/10 | then-starts | found | found, not valid | 7328 / 12457 |
| single/20 | then-again | found | found, not valid | 4470 / 8272 |
| single/20 | then-rescale | found | found, not valid | 7593 / 10421 |
| single/20 | then-starts | found | found, not valid | 20504 / 24363 |
| single/100 | then-hesse | found, not valid | found | 62649 / 62343 |
| peaks-far/3 | default | failed | wrong, valid and accurate | 746 / 474 |
| peaks-far/3 | once | failed | wrong, valid and accurate | 58 / 474 |
| peaks-far/3 | tolerance | failed | wrong, valid and accurate | 746 / 461 |
| peaks-far/3 | gradient | failed | wrong, valid | 747 / 884 |
| peaks-far/3 | precision | failed | wrong, valid and accurate | 755 / 483 |
| peaks-far/3 | checked | found | wrong, valid | 1029 / 503 |
| peaks-far/3 | then-again | found | wrong, valid | 1002 / 514 |
| peaks-far/3 | then-hesse | failed | wrong, valid | 782 / 490 |
| peaks-far/3 | then-hesse-migrad | found | wrong, valid | 1038 / 542 |
| peaks-far/3 | then-strategy-2 | failed | wrong, valid | 1538 / 516 |
| peaks-far/3 | then-simplex | failed | wrong, valid | 1510 / 524 |
| peaks-far/3 | then-tolerance | found | wrong, valid | 1006 / 727 |
| peaks-far/3 | then-steps | failed | wrong, valid | 1526 / 526 |
| peaks-far/3 | then-rescale | failed | wrong, valid and accurate | 746 / 474 |
| peaks-far/3 | then-precision | failed | wrong, valid and accurate | 755 / 483 |
| peaks-far/3 | then-starts | wrong, valid | wrong, valid and accurate | 3892 / 3212 |
