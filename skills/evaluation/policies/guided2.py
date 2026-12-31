# Frozen policy from the blind trial. Keep its original control flow.
# ruff: noqa: SIM102
def solve(p):
    fixed = set(p.fixed)
    n = len(p.start) - len(fixed)
    normal, tight = ("gradient", "tight-gradient") if p.gradient else ("once", "tight")
    reserve = max(18, n // 2 + 12) if p.gradient else 4 * n + 16
    precision = p.precision or 2.22e-16
    best = accepted = None

    def attempt(method, point=None, cap=None):
        nonlocal best, accepted
        if p.remaining < 1:
            return {}
        if point is not None:
            point = list(point)
            for i, (low, high) in enumerate(p.bounds):
                if i in fixed:
                    point[i] = p.start[i]
                else:
                    if low is not None:
                        point[i] = max(low, point[i])
                    if high is not None:
                        point[i] = min(high, point[i])
        result = p.fit(method, start=point, limit=min(p.remaining, cap or p.remaining))
        x = result.get("x")
        value = result.get("fval")
        if x is None or value is None or any(v is None for v in x):
            return result
        if best is None or value < best["fval"]:
            best = result
        if method not in ("lbfgsb", "least-squares") and result["valid"]:
            if accepted is None or value <= accepted["fval"]:
                accepted = result
        return result

    def converged(tolerance):
        if accepted is None:
            return False
        value = abs(accepted["fval"])
        up = abs(p.up)
        floor = 8 * precision * max(value, up)
        if p.residual and value <= floor:
            return True
        edm = accepted.get("edm")
        scale = max(1e-4 * up, min(value, up)) if p.residual else up
        return edm is not None and 0 <= edm <= max(floor, tolerance * scale)

    budget = p.remaining
    initial_cap = (
        min(3 * budget // 4, budget - 2 * reserve) if budget >= 5 * reserve else budget
    )
    first = attempt(normal, cap=initial_cap)
    if n == 0 or converged(2e-10):
        return
    if accepted is not None and p.remaining >= reserve:
        polish = attempt(tight, accepted["x"], cap=max(reserve, 2 * p.remaining // 3))
        if polish.get("valid") or converged(1e-7) or p.remaining < reserve:
            return
    if (
        accepted is None
        and first.get("call_limit")
        and best is not None
        and p.remaining >= reserve
    ):
        attempt(normal, best["x"], cap=max(reserve, p.remaining // 2))
        if converged(2e-10):
            return
    if p.remaining >= 2 * reserve:
        method = "least-squares" if p.residual else ("simplex" if n <= 6 else "lbfgsb")
        cap = p.remaining - reserve
        attempt(method, best["x"] if best is not None else p.start, cap=cap)
        if method != "simplex" and p.remaining >= reserve and best is not None:
            if accepted is None or best["fval"] < accepted["fval"]:
                attempt(normal, best["x"])
        if accepted is not None:
            if not converged(2e-10) and p.remaining >= reserve:
                attempt(tight, accepted["x"])
            return
    if accepted is None and p.remaining >= reserve:
        if best is None or n <= 6:
            point = [
                0.65 * low + 0.35 * high
                if low is not None and high is not None
                else x + (-6 if high is not None else 6) * abs(step)
                for x, step, (low, high) in zip(p.start, p.step, p.bounds)
            ]
            attempt(normal, point)
        else:
            attempt(normal if p.gradient else "default", best["x"])
