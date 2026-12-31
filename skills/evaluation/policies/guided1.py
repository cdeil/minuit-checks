# Frozen policy from the blind trial. Keep its original control flow.
# ruff: noqa: SIM102
def solve(p):
    n = len(p.start) - len(p.fixed)
    ordinary = "gradient" if p.gradient else "once"
    tight = "tight-gradient" if p.gradient else "tight"
    precision = p.precision or 0.0
    primary = ordinary if precision >= 1e-8 else tight
    reserve = max(16, 5 * n + 10)
    best = None
    valid = None
    used_residual = False

    def fit(method, seed=None, cap=None):
        nonlocal best, valid
        if p.remaining < 1:
            return {}
        start = None
        if seed is not None and "x" in seed and None not in seed["x"]:
            start = list(seed["x"])
            for i, (lower, upper) in enumerate(p.bounds):
                if lower is not None:
                    start[i] = max(lower, start[i])
                if upper is not None:
                    start[i] = min(upper, start[i])
            for i in p.fixed:
                start[i] = p.start[i]
        result = p.fit(method, start=start, limit=cap)
        value = result.get("fval")
        if value is not None and "x" in result and None not in result["x"]:
            if best is None or value < best["fval"]:
                best = result
            if method not in ("least-squares", "lbfgsb") and result["valid"]:
                if valid is None or value < valid["fval"]:
                    valid = result
        return result

    def resolved():
        if valid is None:
            return False
        value = valid["fval"]
        floor = max(2e-10 * p.up, 8 * precision * max(abs(value), p.up))
        if best["fval"] < value - floor:
            return False
        if p.residual and 0 <= value <= floor:
            return True
        edm = valid.get("edm")
        return edm is not None and 0 <= edm <= floor and not valid.get("forced")

    if p.residual and not p.gradient and n >= 16 and p.remaining >= 24 * n:
        fit("least-squares", cap=p.remaining // 3)
        used_residual = True
        first = fit(primary, best, p.remaining * 3 // 4)
    else:
        cap = p.remaining * 2 // 3 if p.remaining >= 3 * reserve else None
        first = fit(primary, cap=cap)
    if n == 0 or resolved() or p.remaining < reserve:
        return

    edm = first.get("edm")
    if best is not None and (
        first.get("call_limit") or (edm is not None and 0 <= edm <= 1e-6 * p.up)
    ):
        method = ordinary if valid is None and not first.get("call_limit") else tight
        fit(method, best, max(1, p.remaining // 2))
        if resolved() or p.remaining < reserve:
            return

    if p.residual and not used_residual and p.remaining >= 2 * reserve:
        fit("least-squares", best, p.remaining - reserve)
        fit(
            primary, best, p.remaining - reserve if p.remaining >= 2 * reserve else None
        )
    if resolved() or p.remaining < reserve:
        return

    if n > 12 and p.remaining < 2 * reserve:
        fit(primary if valid is not None else ordinary, best)
        return
    if n <= 12:
        recovery = fit("simplex", best, p.remaining * 2 // 3)
    else:
        recovery = fit("lbfgsb", best, p.remaining - reserve)
    if resolved() or p.remaining < reserve:
        return
    if recovery.get("x") is not None or valid is None:
        fit(primary if valid is not None else ordinary, best)
