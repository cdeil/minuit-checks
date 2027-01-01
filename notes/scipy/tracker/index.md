# Index of all open items

### SLSQP

| Number | Kind | Opened | Last activity | Comments | Labels | About | Class |
|---|---|---|---|---|---|---|---|
| [23665](https://github.com/scipy/scipy/pull/23665) | pull request | 2025-09-23 | 2026-03-12 | 23 | enhancement | Better progress output of SLSQP. |  |
| [23533](https://github.com/scipy/scipy/pull/23533) | pull request | 2025-08-31 | 2025-09-29 | 6 | enhancement, C/C++ | Lets the user reject a step in SLSQP by raising an error. |  |
| [17648](https://github.com/scipy/scipy/issues/17648) | issue | 2022-12-22 | 2026-12-10 | 4 | defect | The SLSQP callback gets the first trial point, not the accepted one. | still there |
| [15179](https://github.com/scipy/scipy/issues/15179) | issue | 2021-12-08 | 2025-03-15 | 3 | enhancement | Asks for a gradient tolerance in SLSQP. | request open |
| [10740](https://github.com/scipy/scipy/issues/10740) | issue | 2019-08-28 | 2024-10-18 | 11 |  | SLSQP says "Inequality constraints incompatible" for other problems. | still there |
| [8065](https://github.com/scipy/scipy/issues/8065) | issue | 2017-10-22 | 2025-03-15 | 5 | defect | SLSQP reports success on a maximum of sin(x). | decision |
| [3824](https://github.com/scipy/scipy/issues/3824) | issue | 2014-07-24 | 2025-03-16 | 5 | defect | SLSQP stops at the start when the objective is small. | decision |

### derivative-free minimizers

| Number | Kind | Opened | Last activity | Comments | Labels | About | Class |
|---|---|---|---|---|---|---|---|
| [27522](https://github.com/scipy/scipy/pull/27522) | pull request | 2026-12-31 | 2026-12-31 |  | defect | Reflects the first simplex of Nelder-Mead at the lower bound. |  |
| [27227](https://github.com/scipy/scipy/issues/27227) | issue | 2026-12-16 | 2026-12-20 | 2 | defect | Nelder-Mead started on a lower bound reports success without moving. | still there |
| [25487](https://github.com/scipy/scipy/pull/25487) | pull request | 2026-06-23 | 2026-06-24 | 2 | defect | Reports failure when a COBYQA callback stops the fit. |  |
| [24598](https://github.com/scipy/scipy/issues/24598) | issue | 2026-02-15 | 2026-02-26 | 10 | defect | The last COBYLA callback does not get the final point. | still there |
| [23698](https://github.com/scipy/scipy/issues/23698) | issue | 2025-09-29 | 2025-09-29 | 4 | defect, upstream bug | COBYLA with a fixed parameter and a constraint raises an error or gives a wrong result. | fixed |
| [15534](https://github.com/scipy/scipy/issues/15534) | issue | 2022-02-06 | 2022-02-07 | 3 | enhancement | Asks for integer parameters in Nelder-Mead. | request open |
| [1477](https://github.com/scipy/scipy/issues/1477) | issue | 2013-04-25 | 2026-01-03 | 20 | Migrated from Trac, enhancement | Asks for BOBYQA. | decision |

### finite differences

| Number | Kind | Opened | Last activity | Comments | Labels | About | Class |
|---|---|---|---|---|---|---|---|
| [27090](https://github.com/scipy/scipy/pull/27090) | pull request | 2026-12-09 | 2026-12-14 | 9 | enhancement, array types | Array API support for approx_derivative. |  |
| [25624](https://github.com/scipy/scipy/pull/25624) | pull request | 2026-07-13 | 2026-12-17 | 6 | enhancement, scipy._lib, Cython, array types | Array API support for ScalarFunction. |  |
| [22804](https://github.com/scipy/scipy/issues/22804) | issue | 2025-04-06 | 2026-06-19 | 9 | enhancement, C/C++, Cython | The module _group_columns is large on Windows. | request open |
| [19936](https://github.com/scipy/scipy/issues/19936) | issue | 2024-01-21 | 2024-01-27 | 3 |  | approx_fprime returns shape (1,) instead of (1, 1) for one parameter. | decision |
| [18772](https://github.com/scipy/scipy/issues/18772) | issue | 2023-06-27 | 2023-07-01 | 6 | enhancement | check_grad is wrong for functions with complex values. | fixed |
| [7766](https://github.com/scipy/scipy/issues/7766) | issue | 2017-08-20 | 2022-12-29 | 2 | enhancement | Asks for a relative error in check_grad. | decision |

### global

| Number | Kind | Opened | Last activity | Comments | Labels | About | Class |
|---|---|---|---|---|---|---|---|
| [27512](https://github.com/scipy/scipy/pull/27512) | pull request | 2026-12-30 | 2026-12-31 | 4 | defect | Counts all sampling calls of shgo in nfev. |  |
| [27399](https://github.com/scipy/scipy/pull/27399) | pull request | 2026-12-24 | 2026-12-25 |  | defect | Makes shgo respect constraints in its results. |  |
| [27364](https://github.com/scipy/scipy/pull/27364) | pull request | 2026-12-22 | 2027-01-01 | 9 | defect | Lets shgo return the best sampled point and skip invalid ones. |  |
| [27334](https://github.com/scipy/scipy/issues/27334) | issue | 2026-12-21 | 2026-12-21 |  | defect | shgo reports too few function calls when the last iterations find no new candidate. | still there |
| [27333](https://github.com/scipy/scipy/pull/27333) | pull request | 2026-12-21 | 2026-12-24 | 2 | defect | Makes dual_annealing respect maxfun in the start and restart phase. |  |
| [27324](https://github.com/scipy/scipy/issues/27324) | issue | 2026-12-20 | 2026-12-20 | 2 | defect | dual_annealing makes more calls than maxfun allows. | still there |
| [27318](https://github.com/scipy/scipy/pull/27318) | pull request | 2026-12-20 | 2026-12-23 | 7 | defect | Keeps a better point that dual_annealing finds at a restart. |  |
| [27310](https://github.com/scipy/scipy/issues/27310) | issue | 2026-12-20 | 2026-12-22 | 1 | defect | dual_annealing forgets a better point found at a restart, and a NaN at the start sticks. | still there |
| [27308](https://github.com/scipy/scipy/issues/27308) | issue | 2026-12-20 | 2026-12-20 | 1 | defect | shgo returns a point that is worse than one it has already evaluated. | still there |
| [27231](https://github.com/scipy/scipy/pull/27231) | pull request | 2026-12-16 | 2026-12-16 |  | defect | Uses the middle of the bounds for the first constraint call in shgo. |  |
| [27196](https://github.com/scipy/scipy/issues/27196) | issue | 2026-12-14 | 2026-12-14 |  |  | shgo calls the constraint function at an uninitialized point, which makes tests fail at random. | still there |
| [27016](https://github.com/scipy/scipy/pull/27016) | pull request | 2026-12-05 | 2026-12-30 | 4 | maintenance, RFC | Rewrites the direct optimizer in C++. |  |
| [26977](https://github.com/scipy/scipy/issues/26977) | issue | 2026-12-03 | 2026-12-03 |  | defect | shgo finds feasible Sobol points but never evaluates the function. | still there |
| [26959](https://github.com/scipy/scipy/issues/26959) | issue | 2026-12-03 | 2026-12-03 |  | defect | shgo keeps old triangulation edges, so two iterations give a worse result than one. | still there |
| [26904](https://github.com/scipy/scipy/pull/26904) | pull request | 2026-11-30 | 2026-12-17 |  | defect | Passes the bounds to COBYLA, Nelder-Mead, Powell and trust-constr in shgo. |  |
| [26903](https://github.com/scipy/scipy/pull/26903) | pull request | 2026-11-30 | 2026-12-17 |  | defect | Evaluates all Sobol points of shgo in 3 or more dimensions. |  |
| [26901](https://github.com/scipy/scipy/pull/26901) | pull request | 2026-11-29 | 2026-12-21 | 8 | defect | Keeps integers of differential_evolution inside the bounds. |  |
| [26895](https://github.com/scipy/scipy/pull/26895) | pull request | 2026-11-29 | 2026-12-29 | 3 | defect | Keeps the local constraints of the user in shgo. |  |
| [26886](https://github.com/scipy/scipy/issues/26886) | issue | 2026-11-29 | 2026-11-29 |  | defect | differential_evolution with integrality can return an integer outside the bounds. | still there |
| [26883](https://github.com/scipy/scipy/issues/26883) | issue | 2026-11-29 | 2026-11-29 | 11 | defect | shgo drops part of the Sobol or Halton points from the second iteration on. | still there |
| [26882](https://github.com/scipy/scipy/issues/26882) | issue | 2026-11-29 | 2026-11-29 |  | defect | shgo never evaluates some Sobol points in 3 or more dimensions. | still there |
| [26881](https://github.com/scipy/scipy/issues/26881) | issue | 2026-11-29 | 2026-11-29 |  | defect | shgo replaces the constraints given for the local method by the global ones. | still there |
| [26880](https://github.com/scipy/scipy/issues/26880) | issue | 2026-11-29 | 2026-11-29 |  | defect | shgo leaves the bounds with COBYLA, Nelder-Mead, Powell and trust-constr and reports success. | still there |
| [26057](https://github.com/scipy/scipy/pull/26057) | pull request | 2026-08-29 | 2026-11-25 | 8 | enhancement | Makes small values of visit work in dual_annealing. |  |
| [25883](https://github.com/scipy/scipy/pull/25883) | pull request | 2026-08-10 | 2026-08-10 |  | defect | Lets minhgrd work together with minimize_every_iter in shgo. |  |
| [25865](https://github.com/scipy/scipy/pull/25865) | pull request | 2026-08-09 | 2026-08-18 | 6 | Documentation | Corrects four option descriptions of shgo. |  |
| [25845](https://github.com/scipy/scipy/issues/25845) | issue | 2026-08-07 | 2026-08-10 | 2 | defect | shgo with minhgrd always stops after one iteration. | still there |
| [25841](https://github.com/scipy/scipy/issues/25841) | issue | 2026-08-07 | 2026-08-10 | 2 | Documentation | The shgo docs use a parameter name that does not exist (maxhgrd). | still there |
| [25840](https://github.com/scipy/scipy/issues/25840) | issue | 2026-08-07 | 2026-08-11 | 1 | Documentation | The shgo docs do not say that f_tol works only together with f_min. | still there |
| [25839](https://github.com/scipy/scipy/issues/25839) | issue | 2026-08-07 | 2026-08-11 | 2 | Documentation | The shgo docs say that maxfev goes to the local method, but it is filtered out. | still there |
| [25777](https://github.com/scipy/scipy/pull/25777) | pull request | 2026-08-03 | 2026-08-03 |  | maintenance | Avoids a second evaluation of the first population in differential_evolution. |  |
| [21942](https://github.com/scipy/scipy/issues/21942) | issue | 2024-11-24 | 2026-11-21 | 3 | defect | shgo ignores an equality constraint. | still there |
| [20028](https://github.com/scipy/scipy/issues/20028) | issue | 2024-02-05 | 2026-08-04 | 7 | defect | shgo silently drops the options for the local minimizer. | still there |
| [19915](https://github.com/scipy/scipy/pull/19915) | pull request | 2024-01-19 | 2024-05-18 | 8 | enhancement | Gives shgo its own logger instead of the root logger. |  |
| [19567](https://github.com/scipy/scipy/issues/19567) | issue | 2023-11-20 | 2023-11-21 | 11 | enhancement | Wish for a new method, the barycenter method. | decision |
| [18717](https://github.com/scipy/scipy/issues/18717) | issue | 2023-06-21 | 2026-12-19 | 7 | defect | shgo with the default simplicial sampling misses feasible points and good minima. | still there |
| [18436](https://github.com/scipy/scipy/pull/18436) | pull request | 2023-05-06 | 2024-01-16 | 13 | enhancement, needs-work, needs-decision | Adds the global optimizer Shuffled Complex Evolution. |  |
| [18201](https://github.com/scipy/scipy/pull/18201) | pull request | 2023-03-27 | 2023-12-25 | 10 | enhancement, needs-work | Lets dual_annealing use a separate function for the local search, for functions that return the gradient too. |  |
| [17560](https://github.com/scipy/scipy/pull/17560) | pull request | 2022-12-07 | 2023-12-24 | 5 | enhancement, needs-decision | Adds CMA-ES as a method of minimize. |  |
| [17133](https://github.com/scipy/scipy/issues/17133) | issue | 2022-10-02 | 2023-02-01 | 17 | enhancement | basinhopping(disp=True) prints too few digits. | still there |
| [16260](https://github.com/scipy/scipy/issues/16260) | issue | 2022-05-24 | 2023-04-03 | 6 | defect | shgo returns a point that violates an equality constraint and reports success. | still there |
| [15292](https://github.com/scipy/scipy/issues/15292) | issue | 2021-12-27 | 2022-03-12 | 5 | enhancement | dual_annealing has no stopping rule except the limits. | decision |
| [13813](https://github.com/scipy/scipy/issues/13813) | issue | 2021-04-06 | 2024-01-01 | 6 |  | List of eleven usability complaints about shgo. | partly fixed |
| [12829](https://github.com/scipy/scipy/issues/12829) | issue | 2020-09-08 | 2020-09-09 |  | enhancement | Wish to use least_squares as the local method of the global optimizers. | decision |
| [12384](https://github.com/scipy/scipy/issues/12384) | issue | 2020-06-19 | 2021-02-28 | 3 | defect | dual_annealing documents visit in (1, 3], but small values do not work. | still there |
| [11016](https://github.com/scipy/scipy/issues/11016) | issue | 2019-11-05 | 2019-11-11 |  | query | Question whether brute could use a sparse grid to save memory. | decision |
| [10831](https://github.com/scipy/scipy/issues/10831) | issue | 2019-09-16 | 2020-07-10 | 3 | defect | dual_annealing does not pass its bounds to a local method that the user selects. | decision |
| [10538](https://github.com/scipy/scipy/issues/10538) | issue | 2019-07-28 | 2023-01-28 | 2 | enhancement | shgo with default settings fails if the function has the same value at both ends and in the middle. | still there |
| [10429](https://github.com/scipy/scipy/issues/10429) | issue | 2019-07-09 | 2023-01-28 | 5 | enhancement | shgo with default settings does not minimize the variance at a fixed mean. | still there |

### gradient minimizers

| Number | Kind | Opened | Last activity | Comments | Labels | About | Class |
|---|---|---|---|---|---|---|---|
| [27491](https://github.com/scipy/scipy/pull/27491) | pull request | 2026-12-29 | 2026-12-30 |  | enhancement | Lets Newton-CG go on when the function no longer changes in double precision. |  |
| [27287](https://github.com/scipy/scipy/pull/27287) | pull request | 2026-12-19 | 2026-12-19 |  | Documentation | Documents the values of messages and disp in fmin_tnc. |  |
| [27203](https://github.com/scipy/scipy/pull/27203) | pull request | 2026-12-15 | 2026-12-15 |  | Documentation | Adds an example to fmin_ncg. |  |
| [26616](https://github.com/scipy/scipy/pull/26616) | pull request | 2026-11-04 | 2026-12-09 | 5 | enhancement | Adds a limited-memory BFGS Hessian strategy. |  |
| [26458](https://github.com/scipy/scipy/pull/26458) | pull request | 2026-10-20 | 2026-11-22 |  | defect | Returns the function value that belongs to x after a failed line search of L-BFGS-B. |  |
| [26137](https://github.com/scipy/scipy/issues/26137) | issue | 2026-09-09 | 2026-09-17 | 3 | enhancement | Profiles of L-BFGS-B: where the time goes. | request open |
| [26038](https://github.com/scipy/scipy/issues/26038) | issue | 2026-08-27 | 2026-09-09 | 4 | enhancement | Proposes a new limited-memory quasi-Newton method. | request open |
| [25583](https://github.com/scipy/scipy/pull/25583) | pull request | 2026-07-07 | 2026-11-17 | 5 | enhancement, scipy._lib, array types | Array API support for Newton-CG. |  |
| [25451](https://github.com/scipy/scipy/pull/25451) | pull request | 2026-06-20 | 2026-11-18 |  | Documentation | Adds an example to fmin_ncg. |  |
| [24193](https://github.com/scipy/scipy/issues/24193) | issue | 2025-12-19 | 2025-12-20 | 3 | defect | BFGS with a float32 start vector reports success far from the minimum. | partly fixed |
| [23944](https://github.com/scipy/scipy/issues/23944) | issue | 2025-11-06 | 2025-12-26 | 21 | defect | BFGS with float32 input converges badly. | still there |
| [23191](https://github.com/scipy/scipy/issues/23191) | issue | 2025-06-20 | 2025-08-28 | 6 | defect | The user function gets slower inside L-BFGS-B since 1.15 on Linux. | cannot tell |
| [23161](https://github.com/scipy/scipy/issues/23161) | issue | 2025-06-13 | 2025-09-11 | 20 | defect | L-BFGS-B stops early on a simple function since 1.15. | decision |
| [22933](https://github.com/scipy/scipy/issues/22933) | issue | 2025-05-05 | 2026-12-05 | 5 | Documentation | The values of messages in fmin_tnc are not documented. | still there |
| [21787](https://github.com/scipy/scipy/pull/21787) | pull request | 2024-10-31 | 2024-11-01 | 1 | maintenance | Faster BFGS update. |  |
| [20213](https://github.com/scipy/scipy/issues/20213) | issue | 2024-03-07 | 2024-07-14 | 4 | query | Newton-CG started exactly on a maximum stays there. | decision |
| [15643](https://github.com/scipy/scipy/issues/15643) | issue | 2022-02-23 | 2024-07-07 | 5 | enhancement | BFGS and CG throw away the best point when the line search fails. | still there |
| [14046](https://github.com/scipy/scipy/issues/14046) | issue | 2021-05-15 | 2023-08-28 | 7 | enhancement | Asks for a limited-memory Hessian update for trust-constr. | request open |
| [7047](https://github.com/scipy/scipy/issues/7047) | issue | 2017-02-14 | 2017-03-25 |  | enhancement | Asks to pass a Hessian to TNC. | request open |

### isotonic_regression

| Number | Kind | Opened | Last activity | Comments | Labels | About | Class |
|---|---|---|---|---|---|---|---|
| [25932](https://github.com/scipy/scipy/pull/25932) | pull request | 2026-08-15 | 2026-09-07 | 2 | defect | Returns an empty result from isotonic_regression for empty input. |  |
| [25886](https://github.com/scipy/scipy/issues/25886) | issue | 2026-08-11 | 2026-08-13 | 4 | defect | isotonic_regression writes outside its array for empty input and can crash on Windows. | still there |
| [24997](https://github.com/scipy/scipy/pull/24997) | pull request | 2026-04-09 | 2026-06-07 | 9 | maintenance, C/C++, Meson | Binds the isotonic kernel without pybind11. |  |
| [24995](https://github.com/scipy/scipy/pull/24995) | pull request | 2026-04-09 | 2026-11-14 | 25 | Build issues, maintenance, C/C++, Meson, array types | Moves the isotonic kernel to nanobind and adds array API support. |  |

### least squares

| Number | Kind | Opened | Last activity | Comments | Labels | About | Class |
|---|---|---|---|---|---|---|---|
| [26416](https://github.com/scipy/scipy/issues/26416) | issue | 2026-10-15 | 2026-10-15 |  | defect | least_squares with trf and the exact solver takes poor steps when the Jacobian is rank deficient. | still there |
| [26058](https://github.com/scipy/scipy/issues/26058) | issue | 2026-08-29 | 2026-08-30 | 12 | enhancement | Asks to offer nnls in cython_optimize. | request open |
| [25853](https://github.com/scipy/scipy/pull/25853) | pull request | 2026-08-08 | 2026-12-16 | 7 | defect | Treats a 1x1 sigma in curve_fit as a covariance matrix. |  |
| [25006](https://github.com/scipy/scipy/issues/25006) | issue | 2026-04-12 | 2026-04-14 | 3 | query | test_workers of least_squares fails once in a build on a server with 64 cores. | cannot tell |
| [24590](https://github.com/scipy/scipy/issues/24590) | issue | 2026-02-14 | 2026-02-15 | 6 | maintenance | Asks for stdbool types in the MINPACK C module. | decision |
| [22872](https://github.com/scipy/scipy/issues/22872) | issue | 2025-04-22 | 2025-04-23 | 4 | enhancement | Asks for general constraints in least_squares. | request open |
| [22568](https://github.com/scipy/scipy/issues/22568) | issue | 2025-02-20 | 2025-02-22 | 8 | defect | curve_fit gives other errors with trf than with lm for parameters of very different size. | still there |
| [22414](https://github.com/scipy/scipy/issues/22414) | issue | 2025-01-27 | 2025-02-07 | 5 | enhancement | Asks for a start value in lsq_linear. | request open |
| [22377](https://github.com/scipy/scipy/issues/22377) | issue | 2025-01-21 | 2025-01-22 | 3 | defect | curve_fit fails for one data point with a 1x1 covariance matrix. | still there |
| [20826](https://github.com/scipy/scipy/issues/20826) | issue | 2024-05-28 | 2025-04-15 | 7 | enhancement | Asks for one function that returns residuals and Jacobian in least_squares. | request open |
| [18925](https://github.com/scipy/scipy/issues/18925) | issue | 2023-07-20 | 2025-01-28 | 10 | enhancement | Asks that curve_fit returns nan instead of raising when a fit fails. | request open |
| [18161](https://github.com/scipy/scipy/issues/18161) | issue | 2023-03-16 | 2023-06-14 | 18 | defect | The derivative step of least_squares ignores x_scale and is tiny at x = 0. | decision |
| [15178](https://github.com/scipy/scipy/issues/15178) | issue | 2021-12-08 | 2021-12-11 |  | defect | least_squares with lm and an exact Jacobian ends in a bad valley. | decision |
| [13597](https://github.com/scipy/scipy/issues/13597) | issue | 2021-02-22 | 2021-03-09 |  | defect | lsq_linear with a sparse matrix uses far too much memory. | fixed |
| [12584](https://github.com/scipy/scipy/issues/12584) | issue | 2020-07-19 | 2020-08-13 | 1 |  | curve_fit accepts absolute_sigma=True without sigma. | decision |
| [12291](https://github.com/scipy/scipy/issues/12291) | issue | 2020-06-01 | 2022-12-11 | 5 |  | Asks for a stop in least_squares when the cost is small. | request met |
| [4777](https://github.com/scipy/scipy/issues/4777) | issue | 2015-04-28 | 2026-08-31 | 9 |  | leastsq with inf or nan in the residuals may crash. | decision |

### line search

| Number | Kind | Opened | Last activity | Comments | Labels | About | Class |
|---|---|---|---|---|---|---|---|
| [27365](https://github.com/scipy/scipy/pull/27365) | pull request | 2026-12-22 | 2026-12-22 |  | defect | Limits the first step to amax in line_search_wolfe1. |  |
| [26869](https://github.com/scipy/scipy/pull/26869) | pull request | 2026-11-28 | 2026-12-30 |  | defect | Repairs the safety margin in _zoom for reversed intervals. |  |
| [26453](https://github.com/scipy/scipy/pull/26453) | pull request | 2026-10-19 | 2026-12-13 | 5 | defect | Returns None from _cubicmin instead of raising. |  |
| [26386](https://github.com/scipy/scipy/issues/26386) | issue | 2026-10-12 | 2026-10-13 | 7 | defect | line_search raises ValueError for a large but valid c1. | still there |
| [25397](https://github.com/scipy/scipy/pull/25397) | pull request | 2026-06-16 | 2026-06-17 |  | enhancement | Adds zoom_maxiter to line_search. |  |
| [22865](https://github.com/scipy/scipy/pull/22865) | pull request | 2025-04-20 | 2026-12-13 | 25 | defect | Keeps float32 in the line search. |  |
| [22551](https://github.com/scipy/scipy/pull/22551) | pull request | 2025-02-18 | 2025-02-20 | 2 | maintenance | Removes a variable in scalar_search_wolfe2. |  |
| [22550](https://github.com/scipy/scipy/issues/22550) | issue | 2025-02-18 | 2025-02-18 |  | maintenance | A variable in scalar_search_wolfe2 has no effect. | still there |
| [22544](https://github.com/scipy/scipy/issues/22544) | issue | 2025-02-17 | 2025-02-20 | 2 | enhancement | A condition in scalar_search_wolfe2 is never true. | still there |
| [17822](https://github.com/scipy/scipy/issues/17822) | issue | 2023-01-19 | 2024-11-06 | 6 | enhancement, needs-decision | Asks for an option for the iteration limit of the inner loop. | request open |
| [17733](https://github.com/scipy/scipy/pull/17733) | pull request | 2023-01-06 | 2023-06-05 | 3 | enhancement | Cheaper derivative along the line for BFGS. |  |
| [14542](https://github.com/scipy/scipy/issues/14542) | issue | 2021-08-04 | 2022-02-22 |  | query | Asks to set the smallest and largest step of BFGS. | decision |
| [13695](https://github.com/scipy/scipy/issues/13695) | issue | 2021-03-17 | 2024-04-08 | 5 | defect | Sign error in the line search when the interval is reversed. | still there |
| [9812](https://github.com/scipy/scipy/issues/9812) | issue | 2019-02-13 | 2026-12-23 |  | defect | line_search_wolfe1 finds nothing when amax is below 1. | still there |
| [9068](https://github.com/scipy/scipy/issues/9068) | issue | 2018-07-24 | 2018-07-29 |  |  | Asks for a cheaper derivative along the line when the gradient is numerical. | request open |

### linprog/milp

| Number | Kind | Opened | Last activity | Comments | Labels | About | Class |
|---|---|---|---|---|---|---|---|
| [27258](https://github.com/scipy/scipy/pull/27258) | pull request | 2026-12-18 | 2026-12-19 |  | defect | Lets linprog accept solutions within the tolerance given to HiGHS. |  |
| [27055](https://github.com/scipy/scipy/pull/27055) | pull request | 2026-12-07 | 2026-12-24 | 3 | defect | Shows warnings of HiGHS while it loads a model. |  |
| [26350](https://github.com/scipy/scipy/pull/26350) | pull request | 2026-10-05 | 2026-10-05 |  | defect | Reports a reached node_limit in milp as status 1. |  |
| [26349](https://github.com/scipy/scipy/pull/26349) | pull request | 2026-10-05 | 2026-12-14 | 2 | defect | Lets linprog and milp set all HiGHS options. |  |
| [26276](https://github.com/scipy/scipy/issues/26276) | issue | 2026-09-25 | 2026-09-26 |  | defect | linprog rejects a solution that is within the tolerance given to HiGHS. | still there |
| [26275](https://github.com/scipy/scipy/pull/26275) | pull request | 2026-09-25 | 2026-09-30 | 2 | Documentation | Documents tolerances for linprog and milp. |  |
| [26195](https://github.com/scipy/scipy/issues/26195) | issue | 2026-09-16 | 2026-09-17 | 2 | defect | A test of the deprecated interior-point method fails with some OpenBLAS builds. | cannot tell |
| [26108](https://github.com/scipy/scipy/pull/26108) | pull request | 2026-09-06 | 2026-11-14 | 2 | Build issues, C/C++, Meson | Moves the HiGHS bindings from pybind11 to nanobind. |  |
| [21591](https://github.com/scipy/scipy/issues/21591) | issue | 2024-09-20 | 2025-12-30 | 8 | enhancement | Wish that linprog(method='highs') uses x0. | decision |
| [20958](https://github.com/scipy/scipy/issues/20958) | issue | 2024-06-14 | 2025-12-30 | 4 | query | Question about high memory use of milp after an hour in a notebook. | cannot tell |
| [20729](https://github.com/scipy/scipy/issues/20729) | issue | 2024-05-16 | 2024-05-17 | 3 | enhancement | Wish that linear_sum_assignment accepts a function instead of a matrix. | decision |
| [20336](https://github.com/scipy/scipy/issues/20336) | issue | 2024-03-26 | 2026-12-07 | 23 | defect | HiGHS drops small matrix coefficients, linprog reports success and residual 0. | still there |
| [20116](https://github.com/scipy/scipy/issues/20116) | issue | 2024-02-20 | 2025-12-30 | 11 | defect, upstream bug | milp calls a feasible problem infeasible for a coefficient of 1e12. | still there |
| [19451](https://github.com/scipy/scipy/issues/19451) | issue | 2023-10-29 | 2024-12-13 | 10 | enhancement, maintenance | Design of callbacks for linprog and milp with HiGHS. | decision |
| [19420](https://github.com/scipy/scipy/pull/19420) | pull request | 2023-10-22 | 2026-12-14 | 20 | enhancement | Adds callbacks to linprog and milp with HiGHS. |  |
| [18789](https://github.com/scipy/scipy/issues/18789) | issue | 2023-06-29 | 2026-09-25 | 9 | enhancement, Documentation, sustain-2026 | Document that integer variables are integer only within a tolerance. | still there |
| [18709](https://github.com/scipy/scipy/issues/18709) | issue | 2023-06-20 | 2023-06-22 | 2 | enhancement | Wish for a mixed-integer linear fractional solver. | decision |
| [17951](https://github.com/scipy/scipy/issues/17951) | issue | 2023-02-09 | 2023-03-12 | 5 | enhancement | Dual values: zeros instead of nothing for integer problems, and none from milp. | still there |
| [15707](https://github.com/scipy/scipy/issues/15707) | issue | 2022-03-07 | 2026-05-15 | 13 | deprecated | Removal of the deprecated linprog methods. | decision |
| [14593](https://github.com/scipy/scipy/issues/14593) | issue | 2021-08-17 | 2022-02-02 | 8 | enhancement | Wish for readers and writers of .mps and .lp files. | decision |
| [14320](https://github.com/scipy/scipy/issues/14320) | issue | 2021-06-29 | 2024-11-30 | 13 | enhancement | Wish to write the HiGHS output to a file. | partly fixed |

### minimize general

| Number | Kind | Opened | Last activity | Comments | Labels | About | Class |
|---|---|---|---|---|---|---|---|
| [27481](https://github.com/scipy/scipy/pull/27481) | pull request | 2026-12-29 | 2026-12-29 | 1 | defect | Raises ValueError when the gradient has the wrong length. |  |
| [27480](https://github.com/scipy/scipy/issues/27480) | issue | 2026-12-29 | 2026-12-29 |  | defect | A gradient with the wrong length gives a wrong result with success. | still there |
| [27018](https://github.com/scipy/scipy/issues/27018) | issue | 2026-12-05 | 2026-12-05 |  | enhancement | Proposes a solver for variational inequalities. | request open |
| [26332](https://github.com/scipy/scipy/issues/26332) | issue | 2026-10-02 | 2026-10-12 | 6 | enhancement | Asks for the method and tolerances in the result. | decision |
| [25286](https://github.com/scipy/scipy/pull/25286) | pull request | 2026-06-02 | 2026-12-21 |  | defect | Removes the warning filter in LinearConstraint. |  |
| [25261](https://github.com/scipy/scipy/pull/25261) | pull request | 2026-05-30 | 2026-05-31 | 1 | deprecated | Deprecates keep_feasible=True for methods that ignore it. |  |
| [25123](https://github.com/scipy/scipy/issues/25123) | issue | 2026-05-11 | 2026-05-28 | 3 | defect | LinearConstraint turns warnings of other threads into errors. | still there |
| [24228](https://github.com/scipy/scipy/pull/24228) | pull request | 2025-12-23 | 2026-12-03 | 7 | maintenance | Makes minimize usable with 32-bit input. |  |
| [23079](https://github.com/scipy/scipy/issues/23079) | issue | 2025-05-29 | 2025-05-30 | 6 | enhancement | Asks for args in NonlinearConstraint. | decision |
| [22813](https://github.com/scipy/scipy/issues/22813) | issue | 2025-04-08 | 2025-04-30 | 27 | enhancement | Asks for a cheaper memory of the last point with jac=True. | request open |
| [21184](https://github.com/scipy/scipy/issues/21184) | issue | 2024-07-14 | 2024-07-14 | 2 | enhancement | Asks for coordinate descent. | decision |
| [21061](https://github.com/scipy/scipy/issues/21061) | issue | 2024-06-27 | 2024-07-01 | 17 | duplicate | Asks for the best point in the callback. | decision |
| [18483](https://github.com/scipy/scipy/pull/18483) | pull request | 2023-05-17 | 2023-12-23 | 2 | enhancement, needs-decision | Allows "x in bounds". |  |
| [15717](https://github.com/scipy/scipy/issues/15717) | issue | 2022-03-08 | 2026-09-10 |  | defect | trust-constr returns one multiplier for a two-sided constraint. | decision |
| [13842](https://github.com/scipy/scipy/issues/13842) | issue | 2021-04-11 | 2021-04-18 | 3 |  | Asks for jac=True in constraints. | request open |
| [13480](https://github.com/scipy/scipy/issues/13480) | issue | 2021-01-31 | 2026-12-20 | 8 | enhancement | Asks for a solver for quadratic programs. | request open |
| [10112](https://github.com/scipy/scipy/pull/10112) | pull request | 2019-04-30 | 2023-12-23 | 10 | enhancement, needs-work | Reports failure when the result breaks the constraints. |  |
| [9966](https://github.com/scipy/scipy/issues/9966) | issue | 2019-03-20 | 2019-03-29 | 9 |  | trust-constr ends higher than it started, with success. | still there |
| [8756](https://github.com/scipy/scipy/issues/8756) | issue | 2018-04-18 | 2018-04-25 |  | enhancement, query | Asks for a Newton method with a custom Hessian solver. | request open |
| [8552](https://github.com/scipy/scipy/pull/8552) | pull request | 2018-03-14 | 2024-07-23 | 12 | enhancement, SciPEP | Proposal text for class based optimizers. |  |
| [8414](https://github.com/scipy/scipy/pull/8414) | pull request | 2018-02-14 | 2024-03-14 | 27 | enhancement | Class based optimizers. |  |
| [8375](https://github.com/scipy/scipy/issues/8375) | issue | 2018-02-07 | 2018-02-14 | 7 |  | maxiter should be kept, and the last callback should get the result. | partly fixed |
| [6264](https://github.com/scipy/scipy/issues/6264) | issue | 2016-06-14 | 2016-06-15 | 2 |  | What should happen when the objective returns nan. | partly fixed |
| [4916](https://github.com/scipy/scipy/issues/4916) | issue | 2015-05-27 | 2019-08-12 | 11 | task, Documentation | The docs should say which methods keep the constraints. | still there |

### package-wide

| Number | Kind | Opened | Last activity | Comments | Labels | About | Class |
|---|---|---|---|---|---|---|---|
| [26954](https://github.com/scipy/scipy/pull/26954) | pull request | 2026-12-02 | 2026-12-29 |  | CI | Builds and tests for two Pyodide versions and removes workarounds in the tests. |  |
| [25373](https://github.com/scipy/scipy/pull/25373) | pull request | 2026-06-13 | 2026-06-14 | 1 | maintenance, C/C++ | Adds casts to 64-bit integers in the C code of MINPACK and SLSQP to silence overflow alerts. |  |
| [14014](https://github.com/scipy/scipy/issues/14014) | issue | 2021-05-10 | 2023-05-29 | 10 | defect | test_powell fails on some machines because the path of Powell differs from SciPy 0.7.0. | decision |
| [13351](https://github.com/scipy/scipy/issues/13351) | issue | 2021-01-05 | 2024-01-27 | 5 | scipy.special, task, scipy.linalg, scipy.spatial, maintenance | List of code style findings from a static code analysis in 2021. | partly fixed |

### root finding

| Number | Kind | Opened | Last activity | Comments | Labels | About | Class |
|---|---|---|---|---|---|---|---|
| [27546](https://github.com/scipy/scipy/pull/27546) | pull request | 2027-01-01 | 2027-01-01 |  | scipy.special | Moves the bracket search and the Chandrupatla root finder from optimize to _lib, so that special no longer imports optimize. |  |
| [26774](https://github.com/scipy/scipy/pull/26774) | pull request | 2026-11-20 | 2026-11-20 |  | Documentation | Shows one number per method in the convergence table of the scalar root finders and adds the missing footnote. |  |
| [26591](https://github.com/scipy/scipy/pull/26591) | pull request | 2026-11-02 | 2026-11-02 |  | enhancement, Documentation | Adds the method of Muller as a function and as a method of root_scalar. |  |
| [26404](https://github.com/scipy/scipy/pull/26404) | pull request | 2026-10-13 | 2026-10-13 |  | enhancement, C/C++, Meson | Adds a bisection over the floating point numbers. |  |
| [26294](https://github.com/scipy/scipy/pull/26294) | pull request | 2026-09-28 | 2026-12-31 |  | enhancement | One clear error when the function of root returns another number of values than x has. |  |
| [26069](https://github.com/scipy/scipy/pull/26069) | pull request | 2026-08-31 | 2026-08-31 |  | defect | Gives the Armijo search of the quasi-Newton solvers the real slope. |  |
| [25954](https://github.com/scipy/scipy/pull/25954) | pull request | 2026-08-17 | 2026-08-18 | 1 | enhancement | Saves one function call per iteration in root_scalar with newton and no derivative. |  |
| [25304](https://github.com/scipy/scipy/pull/25304) | pull request | 2026-06-04 | 2026-06-14 |  | Documentation | Adds examples to the docstrings of LinearMixing and ExcitingMixing. |  |
| [25125](https://github.com/scipy/scipy/pull/25125) | pull request | 2026-05-11 | 2026-05-11 |  | Documentation | Explains that eps and epsfcn are not the step itself but are used under a square root. |  |
| [24869](https://github.com/scipy/scipy/issues/24869) | issue | 2026-03-19 | 2026-03-25 | 23 | Documentation | find_root fails if the function uses an array from outside that does not follow the shrinking x; the documentation should explain it. | partly fixed |
| [24771](https://github.com/scipy/scipy/pull/24771) | pull request | 2026-03-09 | 2026-03-17 | 5 | defect | Counts the Jacobian call of the input check in njev. |  |
| [24767](https://github.com/scipy/scipy/issues/24767) | issue | 2026-03-08 | 2026-03-09 | 1 | defect | njev of root with methods hybr and lm is one lower than the real number of Jacobian calls. | still there |
| [24723](https://github.com/scipy/scipy/issues/24723) | issue | 2026-03-03 | 2026-03-09 | 2 | Documentation | The table of convergence rates of the scalar root finders is hard to understand. | request open |
| [24721](https://github.com/scipy/scipy/issues/24721) | issue | 2026-03-03 | 2026-03-05 | 1 | enhancement | Add an exact Newton method to root. | request open |
| [24589](https://github.com/scipy/scipy/issues/24589) | issue | 2026-02-14 | 2026-03-01 | 18 | defect | brentq needs many calls on x**3 with the tightest tolerances and differs from the formula of Brent. | decision |
| [24301](https://github.com/scipy/scipy/pull/24301) | pull request | 2026-01-08 | 2026-05-18 |  | Documentation | Adds the default values to the documentation of root. |  |
| [24032](https://github.com/scipy/scipy/issues/24032) | issue | 2025-11-20 | 2026-08-31 | 10 | defect | The Armijo line search of the quasi-Newton solvers gets -phi(0) instead of the slope of phi at 0. | still there |
| [22635](https://github.com/scipy/scipy/issues/22635) | issue | 2025-03-05 | 2026-09-02 | 23 | Documentation | Default values of the options of root are not in the documentation. | request open |
| [22084](https://github.com/scipy/scipy/pull/22084) | pull request | 2024-12-15 | 2026-03-08 | 4 | enhancement | Adds a method argument to find_root, with secant as second method. |  |
| [21535](https://github.com/scipy/scipy/issues/21535) | issue | 2024-09-10 | 2026-10-05 | 8 | enhancement | bisect should halve the set of floating point numbers, not the interval. | request open |
| [21165](https://github.com/scipy/scipy/issues/21165) | issue | 2024-07-11 | 2025-04-06 | 5 | enhancement | root_scalar with newton and no derivative evaluates the function twice at each point. | request open |
| [21126](https://github.com/scipy/scipy/issues/21126) | issue | 2024-07-06 | 2024-07-07 | 4 | enhancement | Add the method of Muller for complex roots. | request open |
| [20293](https://github.com/scipy/scipy/issues/20293) | issue | 2024-03-20 | 2024-04-28 | 5 | enhancement | bisect returns the last midpoint, even if another evaluated point is closer to the root. | request open |
| [20246](https://github.com/scipy/scipy/issues/20246) | issue | 2024-03-14 | 2024-08-23 | 15 | enhancement | Find all real roots of a function in an interval. | request open |
| [19370](https://github.com/scipy/scipy/issues/19370) | issue | 2023-10-11 | 2025-09-10 | 12 | defect | fsolve stays at the start point for an economic model with 204 equations, pchip and max(.,0)**2. | still there |
| [19116](https://github.com/scipy/scipy/pull/19116) | pull request | 2023-08-23 | 2024-03-14 | 11 | enhancement | Lets newton_krylov use a function for Jacobian times vector. |  |
| [19019](https://github.com/scipy/scipy/pull/19019) | pull request | 2023-08-05 | 2024-06-02 | 16 | Documentation, needs-decision | Writes the meaning of xtol and rtol as a formula instead of a reference to np.allclose. |  |
| [18983](https://github.com/scipy/scipy/issues/18983) | issue | 2023-07-28 | 2026-01-03 | 2 | defect | hybr with an exact Jacobian reports 'not making good progress' although x is already exact. | still there |
| [18364](https://github.com/scipy/scipy/issues/18364) | issue | 2023-04-25 | 2023-04-26 | 5 | defect | brentq raises 'different signs' although the signs differ, and returns a point that is no root. | cannot tell |
| [17565](https://github.com/scipy/scipy/pull/17565) | pull request | 2022-12-08 | 2026-12-25 | 16 | enhancement | Returns a step not below the minimum in one branch of the Armijo search. |  |
| [17564](https://github.com/scipy/scipy/issues/17564) | issue | 2022-12-08 | 2022-12-08 |  | defect | Same as 24032: the Armijo search gets -phi(0) as slope, the Wolfe search gets the real slope. | still there |
| [17511](https://github.com/scipy/scipy/issues/17511) | issue | 2022-11-29 | 2024-01-19 |  | enhancement, needs-decision | The Armijo search can return a step below its minimum of 1e-2. | still there |
| [16938](https://github.com/scipy/scipy/issues/16938) | issue | 2022-08-31 | 2025-09-10 | 5 | defect | hybr with exact Jacobian fails on one step of implicit Euler for the harmonic oscillator, a linear 2x2 problem. | still there |
| [16789](https://github.com/scipy/scipy/issues/16789) | issue | 2022-08-05 | 2025-09-11 | 5 | defect | Two linear problems: a wave equation where hybr and lm return zero, and the harmonic oscillator of 16938. | still there |
| [16724](https://github.com/scipy/scipy/issues/16724) | issue | 2022-07-28 | 2023-04-21 | 3 | defect | With a scalar x0, hybr and lm call the function with shape (1,), all other methods with shape (). | decision |
| [15367](https://github.com/scipy/scipy/issues/15367) | issue | 2022-01-06 | 2023-08-21 | 3 | enhancement | newton_krylov should accept a function for Jacobian times vector. | request open |
| [14475](https://github.com/scipy/scipy/issues/14475) | issue | 2021-07-25 | 2022-12-17 |  | enhancement | The nonlinear solvers need all tolerances to hold at the same time; other codes need one of them. | decision |
| [14439](https://github.com/scipy/scipy/issues/14439) | issue | 2021-07-20 | 2023-05-12 | 1 | enhancement | root should accept bounds. | request open |
| [12625](https://github.com/scipy/scipy/issues/12625) | issue | 2020-07-28 | 2022-12-26 | 1 | enhancement | newton should step back when it leaves the domain of the function. | request open |
| [11793](https://github.com/scipy/scipy/issues/11793) | issue | 2020-04-04 | 2020-04-07 | 2 | task, maintenance, needs-decision | The public Cython API of the root finders imports its functions from a private file, which blocks additions. | decision |
| [10294](https://github.com/scipy/scipy/issues/10294) | issue | 2019-06-12 | 2023-05-19 | 5 | defect | Unclear error when the function of root returns another number of values than x has. | still there |
| [9765](https://github.com/scipy/scipy/issues/9765) | issue | 2019-02-05 | 2019-04-03 | 2 |  | fsolve goes wrong if the user function returns the same array object in each call. | still there |
| [7332](https://github.com/scipy/scipy/issues/7332) | issue | 2017-04-23 | 2017-05-21 | 5 | defect | root with hybr reports success far from a root if the start is at a point with zero slope. | still there |
| [6379](https://github.com/scipy/scipy/issues/6379) | issue | 2016-07-15 | 2023-03-24 | 13 | defect | newton without a derivative (secant) can return a point that is no root; function tolerance and callback are requested. | still there |
| [4227](https://github.com/scipy/scipy/issues/4227) | issue | 2014-12-03 | 2021-01-05 | 10 |  | fsolve returns the start point with status 1 for a function that grows exponentially. | still there |
| [2309](https://github.com/scipy/scipy/issues/2309) | issue | 2013-04-25 | 2023-12-19 | 2 | Migrated from Trac, task | Root finding for large systems with a known sparse Jacobian. | request open |

### scalar minimization

| Number | Kind | Opened | Last activity | Comments | Labels | About | Class |
|---|---|---|---|---|---|---|---|
| [23137](https://github.com/scipy/scipy/issues/23137) | issue | 2025-06-09 | 2025-06-10 | 7 | enhancement | find_minimum calls the function first with shape () and then with shape (1,). | partly fixed |
| [23126](https://github.com/scipy/scipy/issues/23126) | issue | 2025-06-08 | 2025-06-09 | 8 | enhancement | Minimize a function of one integer variable, for example with Fibonacci search. | request open |

### trust region

| Number | Kind | Opened | Last activity | Comments | Labels | About | Class |
|---|---|---|---|---|---|---|---|
| [27114](https://github.com/scipy/scipy/pull/27114) | pull request | 2026-12-10 | 2026-12-14 |  | defect | Lets trust-constr reach full double precision. |  |
| [26449](https://github.com/scipy/scipy/pull/26449) | pull request | 2026-10-19 | 2026-10-19 |  | defect | Repairs the exact trust region step of least_squares. |  |
| [26130](https://github.com/scipy/scipy/issues/26130) | issue | 2026-09-08 | 2026-12-03 | 9 | defect | trust-constr stops at an error of 1e-8 although gtol asks for more. | still there |
| [24109](https://github.com/scipy/scipy/issues/24109) | issue | 2025-12-06 | 2025-12-12 | 2 | defect | trust-constr with keep_feasible=True never leaves the start and reports success. | still there |
| [19720](https://github.com/scipy/scipy/pull/19720) | pull request | 2023-12-20 | 2024-06-18 | 18 | enhancement | Adds the Hessian to the callback. |  |
| [19719](https://github.com/scipy/scipy/issues/19719) | issue | 2023-12-20 | 2023-12-20 |  | enhancement | Asks for the Hessian in the callback of the trust region methods. | request open |
