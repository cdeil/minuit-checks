# Tables behind the profiles

## Our fits, no limits

586 fits, 92 problems

**Accuracy 1e-3**: percent of fits solved within a multiple of the calls of the best method, and within a number of calls divided by (parameters + 1)

| Method | best | 2 times best | 5 times best | 10 times best | 10 calls | 30 calls | 100 calls | 300 calls | 1000 calls | ever |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MIGRAD | 31 | 71 | 91 | 93 | 30 | 83 | 91 | 92 | 94 | 94 |
| BFGS | 7 | 46 | 70 | 80 | 13 | 59 | 83 | 86 | 87 | 87 |
| L-BFGS-B | 13 | 48 | 75 | 83 | 26 | 58 | 79 | 84 | 86 | 86 |
| SLSQP | 16 | 44 | 69 | 73 | 18 | 60 | 73 | 74 | 75 | 75 |
| trust-constr | 7 | 38 | 75 | 85 | 22 | 53 | 78 | 87 | 89 | 89 |
| Nelder-Mead | 5 | 23 | 55 | 66 | 12 | 41 | 65 | 73 | 76 | 76 |
| COBYQA | 19 | 46 | 65 | 73 | 30 | 55 | 72 | 77 | 81 | 81 |
| Powell | 10 | 22 | 70 | 82 | 11 | 42 | 78 | 84 | 85 | 85 |
| MIGRAD, strategy 0 | 33 | 73 | 90 | 91 | 33 | 83 | 90 | 91 | 93 | 93 |
| MIGRAD, strategy 2 | 6 | 40 | 78 | 87 | 10 | 63 | 87 | 91 | 92 | 92 |
| SIMPLEX | 1 | 8 | 22 | 26 | 7 | 21 | 27 | 27 | 27 | 27 |
| SIMPLEX, then MIGRAD | 2 | 18 | 61 | 79 | 8 | 41 | 75 | 88 | 92 | 92 |
| CG | 2 | 22 | 54 | 65 | 16 | 39 | 63 | 74 | 83 | 84 |
| TNC | 2 | 8 | 30 | 43 | 6 | 24 | 44 | 57 | 65 | 66 |
| COBYLA | 2 | 11 | 28 | 36 | 11 | 24 | 34 | 42 | 48 | 48 |

**Accuracy 1e-5**: percent of fits solved within a multiple of the calls of the best method, and within a number of calls divided by (parameters + 1)

| Method | best | 2 times best | 5 times best | 10 times best | 10 calls | 30 calls | 100 calls | 300 calls | 1000 calls | ever |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MIGRAD | 32 | 78 | 91 | 91 | 14 | 69 | 88 | 91 | 92 | 92 |
| BFGS | 13 | 55 | 74 | 80 | 8 | 50 | 77 | 83 | 85 | 85 |
| L-BFGS-B | 12 | 49 | 73 | 77 | 16 | 47 | 71 | 76 | 80 | 80 |
| SLSQP | 19 | 51 | 69 | 71 | 10 | 52 | 70 | 72 | 73 | 73 |
| trust-constr | 7 | 43 | 78 | 84 | 11 | 44 | 73 | 82 | 86 | 86 |
| Nelder-Mead | 3 | 16 | 54 | 61 | 1 | 23 | 57 | 66 | 70 | 70 |
| COBYQA | 14 | 42 | 58 | 66 | 17 | 44 | 62 | 70 | 73 | 73 |
| Powell | 5 | 12 | 46 | 61 | 3 | 20 | 50 | 61 | 63 | 63 |
| MIGRAD, strategy 0 | 31 | 75 | 85 | 85 | 16 | 69 | 83 | 86 | 86 | 87 |
| MIGRAD, strategy 2 | 10 | 54 | 83 | 87 | 5 | 53 | 84 | 89 | 90 | 90 |
| SIMPLEX | 1 | 5 | 11 | 13 | 2 | 8 | 13 | 14 | 14 | 14 |
| SIMPLEX, then MIGRAD | 2 | 24 | 70 | 82 | 2 | 31 | 71 | 87 | 91 | 91 |
| CG | 1 | 17 | 45 | 56 | 6 | 27 | 46 | 62 | 71 | 72 |
| TNC | 1 | 4 | 22 | 30 | 2 | 10 | 28 | 37 | 44 | 45 |
| COBYLA | 1 | 6 | 19 | 26 | 4 | 15 | 25 | 28 | 30 | 30 |

**Accuracy 1e-7**: percent of fits solved within a multiple of the calls of the best method, and within a number of calls divided by (parameters + 1)

| Method | best | 2 times best | 5 times best | 10 times best | 10 calls | 30 calls | 100 calls | 300 calls | 1000 calls | ever |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MIGRAD | 23 | 64 | 71 | 72 | 5 | 46 | 67 | 71 | 72 | 72 |
| BFGS | 15 | 62 | 75 | 78 | 5 | 44 | 73 | 80 | 81 | 81 |
| L-BFGS-B | 15 | 51 | 68 | 70 | 11 | 39 | 65 | 69 | 73 | 73 |
| SLSQP | 28 | 55 | 67 | 67 | 8 | 46 | 65 | 67 | 68 | 68 |
| trust-constr | 9 | 49 | 78 | 82 | 7 | 35 | 69 | 79 | 83 | 83 |
| Nelder-Mead | 2 | 15 | 51 | 59 | 1 | 15 | 50 | 61 | 65 | 65 |
| COBYQA | 11 | 42 | 58 | 66 | 13 | 36 | 58 | 67 | 70 | 70 |
| Powell | 3 | 7 | 28 | 34 | 1 | 11 | 25 | 35 | 37 | 38 |
| MIGRAD, strategy 0 | 22 | 57 | 61 | 62 | 6 | 44 | 58 | 61 | 62 | 62 |
| MIGRAD, strategy 2 | 11 | 45 | 66 | 68 | 4 | 35 | 61 | 68 | 70 | 70 |
| SIMPLEX | 1 | 4 | 5 | 5 | 0 | 2 | 5 | 5 | 5 | 5 |
| SIMPLEX, then MIGRAD | 5 | 19 | 56 | 65 | 0 | 17 | 51 | 67 | 71 | 71 |
| CG | 2 | 14 | 39 | 53 | 3 | 19 | 39 | 54 | 63 | 64 |
| TNC | 0 | 2 | 16 | 24 | 1 | 6 | 20 | 29 | 34 | 34 |
| COBYLA | 0 | 4 | 12 | 16 | 0 | 9 | 13 | 16 | 17 | 17 |

## Published problems, no limits

489 fits, 245 problems

**Accuracy 1e-3**: percent of fits solved within a multiple of the calls of the best method, and within a number of calls divided by (parameters + 1)

| Method | best | 2 times best | 5 times best | 10 times best | 10 calls | 30 calls | 100 calls | 300 calls | 1000 calls | ever |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MIGRAD | 10 | 42 | 76 | 85 | 27 | 71 | 87 | 89 | 90 | 90 |
| BFGS | 7 | 36 | 67 | 79 | 22 | 62 | 83 | 84 | 85 | 85 |
| L-BFGS-B | 19 | 56 | 76 | 81 | 44 | 69 | 81 | 83 | 84 | 84 |
| SLSQP | 15 | 41 | 65 | 71 | 30 | 61 | 72 | 73 | 74 | 74 |
| trust-constr | 11 | 47 | 73 | 80 | 37 | 62 | 77 | 81 | 83 | 83 |
| Nelder-Mead | 6 | 17 | 47 | 64 | 19 | 40 | 67 | 83 | 85 | 85 |
| COBYQA | 25 | 56 | 75 | 79 | 42 | 68 | 77 | 81 | 82 | 82 |
| Powell | 15 | 26 | 59 | 76 | 25 | 47 | 73 | 85 | 86 | 86 |
| MIGRAD, strategy 0 | 11 | 46 | 76 | 84 | 30 | 72 | 85 | 88 | 88 | 88 |
| MIGRAD, strategy 2 | 3 | 18 | 59 | 79 | 7 | 56 | 85 | 90 | 91 | 91 |
| SIMPLEX | 1 | 9 | 28 | 38 | 16 | 31 | 41 | 44 | 44 | 44 |
| SIMPLEX, then MIGRAD | 2 | 13 | 44 | 62 | 17 | 36 | 64 | 86 | 87 | 87 |
| CG | 8 | 42 | 69 | 75 | 38 | 62 | 73 | 78 | 80 | 80 |
| TNC | 3 | 14 | 46 | 63 | 20 | 43 | 66 | 76 | 81 | 81 |
| COBYLA | 19 | 37 | 56 | 62 | 43 | 54 | 61 | 66 | 68 | 69 |

**Accuracy 1e-5**: percent of fits solved within a multiple of the calls of the best method, and within a number of calls divided by (parameters + 1)

| Method | best | 2 times best | 5 times best | 10 times best | 10 calls | 30 calls | 100 calls | 300 calls | 1000 calls | ever |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MIGRAD | 12 | 52 | 77 | 82 | 15 | 52 | 80 | 86 | 87 | 87 |
| BFGS | 11 | 44 | 71 | 76 | 12 | 46 | 78 | 81 | 82 | 82 |
| L-BFGS-B | 19 | 54 | 67 | 73 | 19 | 52 | 72 | 75 | 76 | 76 |
| SLSQP | 17 | 47 | 64 | 67 | 18 | 50 | 66 | 69 | 69 | 69 |
| trust-constr | 8 | 41 | 67 | 75 | 18 | 43 | 68 | 76 | 78 | 78 |
| Nelder-Mead | 4 | 15 | 37 | 56 | 4 | 20 | 51 | 72 | 76 | 76 |
| COBYQA | 19 | 45 | 64 | 69 | 22 | 48 | 64 | 73 | 75 | 76 |
| Powell | 12 | 21 | 46 | 66 | 18 | 29 | 54 | 70 | 75 | 75 |
| MIGRAD, strategy 0 | 11 | 49 | 73 | 78 | 15 | 51 | 77 | 81 | 82 | 82 |
| MIGRAD, strategy 2 | 6 | 30 | 68 | 78 | 4 | 39 | 75 | 87 | 87 | 87 |
| SIMPLEX | 2 | 7 | 17 | 22 | 7 | 15 | 24 | 26 | 26 | 26 |
| SIMPLEX, then MIGRAD | 2 | 15 | 47 | 68 | 8 | 22 | 55 | 83 | 84 | 84 |
| CG | 4 | 30 | 56 | 64 | 18 | 41 | 57 | 65 | 72 | 72 |
| TNC | 1 | 9 | 33 | 49 | 8 | 23 | 45 | 57 | 66 | 66 |
| COBYLA | 10 | 22 | 36 | 43 | 22 | 35 | 42 | 45 | 48 | 48 |

**Accuracy 1e-7**: percent of fits solved within a multiple of the calls of the best method, and within a number of calls divided by (parameters + 1)

| Method | best | 2 times best | 5 times best | 10 times best | 10 calls | 30 calls | 100 calls | 300 calls | 1000 calls | ever |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MIGRAD | 12 | 47 | 71 | 74 | 9 | 36 | 67 | 75 | 77 | 77 |
| BFGS | 9 | 47 | 68 | 72 | 8 | 35 | 68 | 73 | 75 | 75 |
| L-BFGS-B | 17 | 54 | 65 | 67 | 13 | 43 | 63 | 67 | 70 | 70 |
| SLSQP | 21 | 49 | 62 | 63 | 10 | 40 | 61 | 64 | 65 | 65 |
| trust-constr | 7 | 42 | 64 | 68 | 12 | 32 | 59 | 67 | 71 | 71 |
| Nelder-Mead | 4 | 16 | 35 | 52 | 2 | 15 | 40 | 61 | 67 | 68 |
| COBYQA | 15 | 43 | 60 | 65 | 15 | 35 | 57 | 65 | 71 | 72 |
| Powell | 10 | 17 | 39 | 56 | 10 | 23 | 41 | 55 | 60 | 60 |
| MIGRAD, strategy 0 | 10 | 42 | 61 | 62 | 9 | 34 | 58 | 63 | 65 | 65 |
| MIGRAD, strategy 2 | 6 | 30 | 65 | 71 | 3 | 30 | 62 | 74 | 77 | 77 |
| SIMPLEX | 0 | 4 | 10 | 12 | 3 | 7 | 12 | 14 | 14 | 14 |
| SIMPLEX, then MIGRAD | 2 | 16 | 47 | 60 | 4 | 13 | 43 | 70 | 74 | 74 |
| CG | 4 | 25 | 51 | 58 | 11 | 30 | 49 | 58 | 62 | 62 |
| TNC | 1 | 8 | 28 | 41 | 4 | 15 | 35 | 48 | 52 | 52 |
| COBYLA | 8 | 13 | 27 | 31 | 9 | 24 | 31 | 32 | 33 | 33 |

## All with limits

692 fits, 165 problems

**Accuracy 1e-3**: percent of fits solved within a multiple of the calls of the best method, and within a number of calls divided by (parameters + 1)

| Method | best | 2 times best | 5 times best | 10 times best | 10 calls | 30 calls | 100 calls | 300 calls | 1000 calls | ever |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MIGRAD | 20 | 53 | 79 | 87 | 22 | 77 | 89 | 90 | 90 | 91 |
| L-BFGS-B | 9 | 51 | 82 | 87 | 27 | 65 | 85 | 88 | 88 | 88 |
| SLSQP | 28 | 61 | 81 | 84 | 28 | 77 | 84 | 85 | 85 | 85 |
| trust-constr | 6 | 32 | 74 | 86 | 21 | 53 | 84 | 90 | 91 | 91 |
| Nelder-Mead | 3 | 17 | 41 | 50 | 8 | 30 | 54 | 66 | 72 | 72 |
| COBYQA | 29 | 52 | 74 | 80 | 39 | 62 | 77 | 83 | 88 | 88 |
| Powell | 7 | 16 | 51 | 66 | 11 | 39 | 69 | 76 | 76 | 76 |
| MIGRAD, strategy 0 | 22 | 54 | 79 | 87 | 23 | 78 | 89 | 90 | 91 | 91 |
| MIGRAD, strategy 2 | 4 | 33 | 71 | 82 | 6 | 63 | 88 | 90 | 91 | 91 |
| SIMPLEX | 1 | 5 | 15 | 18 | 2 | 15 | 21 | 21 | 21 | 21 |
| SIMPLEX, then MIGRAD | 2 | 18 | 56 | 75 | 4 | 37 | 84 | 91 | 91 | 91 |
| TNC | 1 | 7 | 25 | 41 | 5 | 21 | 48 | 66 | 73 | 73 |
| COBYLA | 6 | 20 | 36 | 42 | 23 | 33 | 43 | 51 | 55 | 56 |

**Accuracy 1e-5**: percent of fits solved within a multiple of the calls of the best method, and within a number of calls divided by (parameters + 1)

| Method | best | 2 times best | 5 times best | 10 times best | 10 calls | 30 calls | 100 calls | 300 calls | 1000 calls | ever |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MIGRAD | 19 | 56 | 79 | 84 | 11 | 64 | 85 | 88 | 88 | 88 |
| L-BFGS-B | 9 | 56 | 78 | 85 | 18 | 55 | 80 | 85 | 86 | 86 |
| SLSQP | 35 | 64 | 78 | 81 | 16 | 69 | 81 | 82 | 82 | 82 |
| trust-constr | 6 | 33 | 74 | 85 | 10 | 43 | 77 | 87 | 88 | 88 |
| Nelder-Mead | 1 | 11 | 37 | 48 | 1 | 17 | 45 | 58 | 63 | 63 |
| COBYQA | 24 | 48 | 69 | 78 | 27 | 52 | 70 | 78 | 84 | 84 |
| Powell | 6 | 11 | 36 | 46 | 5 | 20 | 43 | 49 | 49 | 49 |
| MIGRAD, strategy 0 | 20 | 55 | 77 | 82 | 11 | 65 | 84 | 86 | 86 | 86 |
| MIGRAD, strategy 2 | 5 | 41 | 72 | 80 | 3 | 51 | 82 | 87 | 88 | 88 |
| SIMPLEX | 1 | 2 | 6 | 8 | 0 | 4 | 8 | 8 | 8 | 8 |
| SIMPLEX, then MIGRAD | 3 | 20 | 63 | 78 | 1 | 27 | 79 | 89 | 90 | 90 |
| TNC | 0 | 4 | 16 | 27 | 3 | 9 | 28 | 43 | 53 | 53 |
| COBYLA | 3 | 14 | 29 | 35 | 11 | 25 | 35 | 39 | 42 | 42 |

**Accuracy 1e-7**: percent of fits solved within a multiple of the calls of the best method, and within a number of calls divided by (parameters + 1)

| Method | best | 2 times best | 5 times best | 10 times best | 10 calls | 30 calls | 100 calls | 300 calls | 1000 calls | ever |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MIGRAD | 14 | 45 | 60 | 64 | 3 | 42 | 64 | 68 | 69 | 69 |
| L-BFGS-B | 11 | 55 | 74 | 78 | 15 | 50 | 73 | 78 | 80 | 80 |
| SLSQP | 41 | 65 | 77 | 79 | 13 | 64 | 77 | 79 | 79 | 79 |
| trust-constr | 6 | 35 | 70 | 77 | 6 | 32 | 67 | 78 | 80 | 80 |
| Nelder-Mead | 2 | 10 | 35 | 46 | 1 | 12 | 39 | 51 | 56 | 56 |
| COBYQA | 22 | 47 | 69 | 75 | 20 | 48 | 66 | 75 | 80 | 80 |
| Powell | 3 | 6 | 19 | 25 | 4 | 11 | 21 | 26 | 27 | 27 |
| MIGRAD, strategy 0 | 14 | 41 | 53 | 56 | 4 | 41 | 58 | 59 | 59 | 59 |
| MIGRAD, strategy 2 | 4 | 32 | 56 | 60 | 1 | 30 | 61 | 66 | 67 | 67 |
| SIMPLEX | 0 | 2 | 3 | 3 | 0 | 2 | 3 | 3 | 3 | 3 |
| SIMPLEX, then MIGRAD | 3 | 16 | 49 | 58 | 0 | 16 | 53 | 65 | 66 | 66 |
| TNC | 0 | 4 | 11 | 19 | 2 | 7 | 21 | 31 | 36 | 36 |
| COBYLA | 2 | 11 | 24 | 29 | 6 | 21 | 27 | 30 | 31 | 31 |
