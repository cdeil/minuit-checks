# Known open items: minimize and least squares

One line per item. Class in brackets. See `issues.md` and `pull-requests.md` for details.

## SLSQP

- [23665](https://github.com/scipy/scipy/pull/23665) (pull request): Better progress output of SLSQP.
- [23533](https://github.com/scipy/scipy/pull/23533) (pull request): Lets the user reject a step in SLSQP by raising an error.
- [17648](https://github.com/scipy/scipy/issues/17648) (still there): The SLSQP callback gets the first trial point, not the accepted one.
- [15179](https://github.com/scipy/scipy/issues/15179) (request open): Asks for a gradient tolerance in SLSQP.
- [10740](https://github.com/scipy/scipy/issues/10740) (still there): SLSQP says "Inequality constraints incompatible" for other problems.
- [8065](https://github.com/scipy/scipy/issues/8065) (decision): SLSQP reports success on a maximum of sin(x).
- [3824](https://github.com/scipy/scipy/issues/3824) (decision): SLSQP stops at the start when the objective is small.

## derivative-free minimizers

- [27522](https://github.com/scipy/scipy/pull/27522) (pull request): Reflects the first simplex of Nelder-Mead at the lower bound.
- [27227](https://github.com/scipy/scipy/issues/27227) (still there): Nelder-Mead started on a lower bound reports success without moving.
- [25487](https://github.com/scipy/scipy/pull/25487) (pull request): Reports failure when a COBYQA callback stops the fit.
- [24598](https://github.com/scipy/scipy/issues/24598) (still there): The last COBYLA callback does not get the final point.
- [23698](https://github.com/scipy/scipy/issues/23698) (fixed): COBYLA with a fixed parameter and a constraint raises an error or gives a wrong result.
- [15534](https://github.com/scipy/scipy/issues/15534) (request open): Asks for integer parameters in Nelder-Mead.
- [1477](https://github.com/scipy/scipy/issues/1477) (decision): Asks for BOBYQA.

## finite differences

- [27090](https://github.com/scipy/scipy/pull/27090) (pull request): Array API support for approx_derivative.
- [25624](https://github.com/scipy/scipy/pull/25624) (pull request): Array API support for ScalarFunction.
- [22804](https://github.com/scipy/scipy/issues/22804) (request open): The module _group_columns is large on Windows.
- [19936](https://github.com/scipy/scipy/issues/19936) (decision): approx_fprime returns shape (1,) instead of (1, 1) for one parameter.
- [18772](https://github.com/scipy/scipy/issues/18772) (fixed): check_grad is wrong for functions with complex values.
- [7766](https://github.com/scipy/scipy/issues/7766) (decision): Asks for a relative error in check_grad.

## gradient minimizers

- [27491](https://github.com/scipy/scipy/pull/27491) (pull request): Lets Newton-CG go on when the function no longer changes in double precision.
- [27287](https://github.com/scipy/scipy/pull/27287) (pull request): Documents the values of messages and disp in fmin_tnc.
- [27203](https://github.com/scipy/scipy/pull/27203) (pull request): Adds an example to fmin_ncg.
- [26616](https://github.com/scipy/scipy/pull/26616) (pull request): Adds a limited-memory BFGS Hessian strategy.
- [26458](https://github.com/scipy/scipy/pull/26458) (pull request): Returns the function value that belongs to x after a failed line search of L-BFGS-B.
- [26137](https://github.com/scipy/scipy/issues/26137) (request open): Profiles of L-BFGS-B: where the time goes.
- [26038](https://github.com/scipy/scipy/issues/26038) (request open): Proposes a new limited-memory quasi-Newton method.
- [25583](https://github.com/scipy/scipy/pull/25583) (pull request): Array API support for Newton-CG.
- [25451](https://github.com/scipy/scipy/pull/25451) (pull request): Adds an example to fmin_ncg.
- [24193](https://github.com/scipy/scipy/issues/24193) (partly fixed): BFGS with a float32 start vector reports success far from the minimum.
- [23944](https://github.com/scipy/scipy/issues/23944) (still there): BFGS with float32 input converges badly.
- [23191](https://github.com/scipy/scipy/issues/23191) (cannot tell): The user function gets slower inside L-BFGS-B since 1.15 on Linux.
- [23161](https://github.com/scipy/scipy/issues/23161) (decision): L-BFGS-B stops early on a simple function since 1.15.
- [22933](https://github.com/scipy/scipy/issues/22933) (still there): The values of messages in fmin_tnc are not documented.
- [21787](https://github.com/scipy/scipy/pull/21787) (pull request): Faster BFGS update.
- [20213](https://github.com/scipy/scipy/issues/20213) (decision): Newton-CG started exactly on a maximum stays there.
- [15643](https://github.com/scipy/scipy/issues/15643) (still there): BFGS and CG throw away the best point when the line search fails.
- [14046](https://github.com/scipy/scipy/issues/14046) (request open): Asks for a limited-memory Hessian update for trust-constr.
- [7047](https://github.com/scipy/scipy/issues/7047) (request open): Asks to pass a Hessian to TNC.

## least squares

- [26416](https://github.com/scipy/scipy/issues/26416) (still there): least_squares with trf and the exact solver takes poor steps when the Jacobian is rank deficient.
- [26058](https://github.com/scipy/scipy/issues/26058) (request open): Asks to offer nnls in cython_optimize.
- [25853](https://github.com/scipy/scipy/pull/25853) (pull request): Treats a 1x1 sigma in curve_fit as a covariance matrix.
- [25006](https://github.com/scipy/scipy/issues/25006) (cannot tell): test_workers of least_squares fails once in a build on a server with 64 cores.
- [24590](https://github.com/scipy/scipy/issues/24590) (decision): Asks for stdbool types in the MINPACK C module.
- [22872](https://github.com/scipy/scipy/issues/22872) (request open): Asks for general constraints in least_squares.
- [22568](https://github.com/scipy/scipy/issues/22568) (still there): curve_fit gives other errors with trf than with lm for parameters of very different size.
- [22414](https://github.com/scipy/scipy/issues/22414) (request open): Asks for a start value in lsq_linear.
- [22377](https://github.com/scipy/scipy/issues/22377) (still there): curve_fit fails for one data point with a 1x1 covariance matrix.
- [20826](https://github.com/scipy/scipy/issues/20826) (request open): Asks for one function that returns residuals and Jacobian in least_squares.
- [18925](https://github.com/scipy/scipy/issues/18925) (request open): Asks that curve_fit returns nan instead of raising when a fit fails.
- [18161](https://github.com/scipy/scipy/issues/18161) (decision): The derivative step of least_squares ignores x_scale and is tiny at x = 0.
- [15178](https://github.com/scipy/scipy/issues/15178) (decision): least_squares with lm and an exact Jacobian ends in a bad valley.
- [13597](https://github.com/scipy/scipy/issues/13597) (fixed): lsq_linear with a sparse matrix uses far too much memory.
- [12584](https://github.com/scipy/scipy/issues/12584) (decision): curve_fit accepts absolute_sigma=True without sigma.
- [12291](https://github.com/scipy/scipy/issues/12291) (request met): Asks for a stop in least_squares when the cost is small.
- [4777](https://github.com/scipy/scipy/issues/4777) (decision): leastsq with inf or nan in the residuals may crash.

## line search

- [27365](https://github.com/scipy/scipy/pull/27365) (pull request): Limits the first step to amax in line_search_wolfe1.
- [26869](https://github.com/scipy/scipy/pull/26869) (pull request): Repairs the safety margin in _zoom for reversed intervals.
- [26453](https://github.com/scipy/scipy/pull/26453) (pull request): Returns None from _cubicmin instead of raising.
- [26386](https://github.com/scipy/scipy/issues/26386) (still there): line_search raises ValueError for a large but valid c1.
- [25397](https://github.com/scipy/scipy/pull/25397) (pull request): Adds zoom_maxiter to line_search.
- [22865](https://github.com/scipy/scipy/pull/22865) (pull request): Keeps float32 in the line search.
- [22551](https://github.com/scipy/scipy/pull/22551) (pull request): Removes a variable in scalar_search_wolfe2.
- [22550](https://github.com/scipy/scipy/issues/22550) (still there): A variable in scalar_search_wolfe2 has no effect.
- [22544](https://github.com/scipy/scipy/issues/22544) (still there): A condition in scalar_search_wolfe2 is never true.
- [17822](https://github.com/scipy/scipy/issues/17822) (request open): Asks for an option for the iteration limit of the inner loop.
- [17733](https://github.com/scipy/scipy/pull/17733) (pull request): Cheaper derivative along the line for BFGS.
- [14542](https://github.com/scipy/scipy/issues/14542) (decision): Asks to set the smallest and largest step of BFGS.
- [13695](https://github.com/scipy/scipy/issues/13695) (still there): Sign error in the line search when the interval is reversed.
- [9812](https://github.com/scipy/scipy/issues/9812) (still there): line_search_wolfe1 finds nothing when amax is below 1.
- [9068](https://github.com/scipy/scipy/issues/9068) (request open): Asks for a cheaper derivative along the line when the gradient is numerical.

## minimize general

- [27481](https://github.com/scipy/scipy/pull/27481) (pull request): Raises ValueError when the gradient has the wrong length.
- [27480](https://github.com/scipy/scipy/issues/27480) (still there): A gradient with the wrong length gives a wrong result with success.
- [27018](https://github.com/scipy/scipy/issues/27018) (request open): Proposes a solver for variational inequalities.
- [26332](https://github.com/scipy/scipy/issues/26332) (decision): Asks for the method and tolerances in the result.
- [25286](https://github.com/scipy/scipy/pull/25286) (pull request): Removes the warning filter in LinearConstraint.
- [25261](https://github.com/scipy/scipy/pull/25261) (pull request): Deprecates keep_feasible=True for methods that ignore it.
- [25123](https://github.com/scipy/scipy/issues/25123) (still there): LinearConstraint turns warnings of other threads into errors.
- [24228](https://github.com/scipy/scipy/pull/24228) (pull request): Makes minimize usable with 32-bit input.
- [23079](https://github.com/scipy/scipy/issues/23079) (decision): Asks for args in NonlinearConstraint.
- [22813](https://github.com/scipy/scipy/issues/22813) (request open): Asks for a cheaper memory of the last point with jac=True.
- [21184](https://github.com/scipy/scipy/issues/21184) (decision): Asks for coordinate descent.
- [21061](https://github.com/scipy/scipy/issues/21061) (decision): Asks for the best point in the callback.
- [18483](https://github.com/scipy/scipy/pull/18483) (pull request): Allows "x in bounds".
- [15717](https://github.com/scipy/scipy/issues/15717) (decision): trust-constr returns one multiplier for a two-sided constraint.
- [13842](https://github.com/scipy/scipy/issues/13842) (request open): Asks for jac=True in constraints.
- [13480](https://github.com/scipy/scipy/issues/13480) (request open): Asks for a solver for quadratic programs.
- [10112](https://github.com/scipy/scipy/pull/10112) (pull request): Reports failure when the result breaks the constraints.
- [9966](https://github.com/scipy/scipy/issues/9966) (still there): trust-constr ends higher than it started, with success.
- [8756](https://github.com/scipy/scipy/issues/8756) (request open): Asks for a Newton method with a custom Hessian solver.
- [8552](https://github.com/scipy/scipy/pull/8552) (pull request): Proposal text for class based optimizers.
- [8414](https://github.com/scipy/scipy/pull/8414) (pull request): Class based optimizers.
- [8375](https://github.com/scipy/scipy/issues/8375) (partly fixed): maxiter should be kept, and the last callback should get the result.
- [6264](https://github.com/scipy/scipy/issues/6264) (partly fixed): What should happen when the objective returns nan.
- [4916](https://github.com/scipy/scipy/issues/4916) (still there): The docs should say which methods keep the constraints.

## scalar minimization

- [23137](https://github.com/scipy/scipy/issues/23137) (partly fixed): find_minimum calls the function first with shape () and then with shape (1,).
- [23126](https://github.com/scipy/scipy/issues/23126) (request open): Minimize a function of one integer variable, for example with Fibonacci search.

## trust region

- [27114](https://github.com/scipy/scipy/pull/27114) (pull request): Lets trust-constr reach full double precision.
- [26449](https://github.com/scipy/scipy/pull/26449) (pull request): Repairs the exact trust region step of least_squares.
- [26130](https://github.com/scipy/scipy/issues/26130) (still there): trust-constr stops at an error of 1e-8 although gtol asks for more.
- [24109](https://github.com/scipy/scipy/issues/24109) (still there): trust-constr with keep_feasible=True never leaves the start and reports success.
- [19720](https://github.com/scipy/scipy/pull/19720) (pull request): Adds the Hessian to the callback.
- [19719](https://github.com/scipy/scipy/issues/19719) (request open): Asks for the Hessian in the callback of the trust region methods.
