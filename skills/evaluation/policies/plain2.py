# Frozen policy from the blind trial. Keep its original control flow.
# ruff: noqa: SIM102
def solve(p):
    n = len(p.start) - len(p.fixed)
    ordinary = "gradient" if p.gradient else "once"
    strict = "tight-gradient" if p.gradient else "tight"
    precision = p.precision or 0
    primary = strict if precision < 1e-8 else ordinary
    startup = max(16, 2 * n + 8)
    reserve = max(36, 5 * n + 12)
    fixed = set(p.fixed)
    seed = None
    seed_value = float("inf")
    best = None

    def attempt(method, share=1.0, use_seed=True, keep=0):
        nonlocal seed, seed_value, best
        budget = p.remaining
        if budget <= keep:
            return {}
        limit = min(budget - keep, max(startup, int(share * budget)))
        result = p.fit(method, start=seed if use_seed else None, limit=limit)
        value = result.get("fval")
        point = result.get("x")
        if value is not None and point is not None and value < seed_value:
            feasible = list(point)
            for i, (low, high) in enumerate(p.bounds):
                if i in fixed or feasible[i] is None:
                    feasible[i] = p.start[i]
                if low is not None and feasible[i] < low:
                    feasible[i] = low
                if high is not None and feasible[i] > high:
                    feasible[i] = high
            seed, seed_value = tuple(feasible), value
        if (
            method not in ("least-squares", "lbfgsb")
            and result["valid"]
            and value is not None
        ):
            if best is None or value < best["fval"]:
                best = result
        return result

    def settled(result):
        if not result or not result.get("valid") or result.get("call_limit"):
            return False
        edm = result.get("edm")
        value = result.get("fval")
        if edm is None or value is None:
            return False
        target = max(1e-10 * p.up, 8 * max(precision, 2.2e-16) * abs(value))
        return edm <= target

    if n == 0:
        attempt(ordinary)
        return
    initial_budget = p.remaining
    if n >= 24 and not p.gradient and p.residual and initial_budget >= 20 * n + 100:
        attempt("least-squares", 0.55, use_seed=False, keep=reserve)
    keep = startup if p.remaining >= startup + reserve else 0
    first = attempt(primary, 0.78 if keep else 1.0, keep=keep)
    if settled(first) or p.remaining < startup:
        return

    if first.get("valid") and not first.get("call_limit"):
        if primary == ordinary and precision >= 1e-8:
            if settled(first) or not p.residual or p.remaining < 2 * reserve:
                return
        elif first.get("at_limit") and first.get("edm") is not None:
            if first["edm"] <= 1e-8 * p.up:
                return

    rescue = ordinary if best is None else strict
    if p.residual and p.remaining >= reserve + startup:
        attempt("least-squares", 0.60, keep=reserve)
        rescue = primary
    elif n <= 12 and p.remaining >= reserve + startup and best is None:
        rescue = "simplex"
    elif seed is None and p.remaining >= 3 * startup:
        attempt("lbfgsb", 0.55, keep=startup)
    keep = startup if p.remaining >= 2 * startup else 0
    result = attempt(rescue, 0.80 if keep else 1.0, keep=keep)

    if p.remaining >= startup and not settled(result):
        if best is None:
            attempt(ordinary if p.gradient else "default")
        elif result.get("valid") and primary == strict and rescue != strict:
            attempt(strict)
