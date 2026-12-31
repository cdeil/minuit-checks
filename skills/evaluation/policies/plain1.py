# Frozen policy from the blind trial. Keep its original control flow.
# ruff: noqa: SIM102
from math import inf, isfinite


def solve(p):
    start = tuple(p.start)
    fixed = set(p.fixed)
    dimension = len(start) - len(fixed)
    precision = p.precision or 0.0
    ordinary = "gradient" if p.gradient else "once"
    tight = "tight-gradient" if p.gradient else "tight"
    primary = ordinary if precision >= 1e-8 else tight
    refit = 16 + (2 if p.gradient else 4) * dimension
    best_x, best_f = start, inf

    def attempt(method, limit=None, initial=False):
        nonlocal best_x, best_f
        if p.remaining <= 0:
            return {}
        limit = p.remaining if limit is None else min(limit, p.remaining)
        result = p.fit(method, start=None if initial else best_x, limit=limit)
        cost, point = result.get("fval"), result.get("x")
        if cost is None or point is None or cost > best_f or not isfinite(cost):
            return result
        if any(value is None or not isfinite(value) for value in point):
            return result
        feasible = []
        for index, (value, bound) in enumerate(zip(point, p.bounds)):
            lower, upper = bound or (None, None)
            if lower is not None:
                value = max(lower, value)
            if upper is not None:
                value = min(upper, value)
            feasible.append(start[index] if index in fixed else value)
        best_x, best_f = tuple(feasible), cost
        return result

    def good(result):
        cost, edm = result.get("fval"), result.get("edm")
        if not result.get("valid") or cost is None or edm is None:
            return False
        resolution = max(precision, 2.22e-16) * max(1.0, abs(cost))
        target = max(3e-10 * p.up, 4 * resolution)
        return edm <= target and cost - best_f <= target

    budget = p.remaining
    first_limit = budget
    if dimension and budget >= 3 * refit:
        reserve = max(refit, budget // 4)
        first_limit = min(
            budget - reserve, max(2 * refit, 100 + 20 * dimension + dimension**2)
        )
    first = attempt(primary, first_limit, initial=True)
    if good(first) or not dimension:
        return

    edm = first.get("edm")
    near = first.get("x") is not None and edm is not None and edm <= 0.01 * p.up
    if p.remaining >= 2 * refit and (first.get("valid") or near):
        polish = primary if first.get("valid") else ordinary
        if good(attempt(polish, min(2 * refit, p.remaining // 2))):
            return

    rescue = (
        "least-squares"
        if p.residual
        else ("lbfgsb" if p.gradient or dimension >= 5 else None)
    )
    if rescue and p.remaining >= 2 * refit:
        previous = best_x
        attempt(rescue, min(2 * p.remaining // 3, p.remaining - refit))
        if best_x != previous and good(
            attempt(primary, max(refit, 2 * p.remaining // 3))
        ):
            return

    if p.remaining >= 2 * refit:
        if good(attempt("simplex", 3 * p.remaining // 4)):
            return
    attempt(ordinary if p.gradient else "default")
