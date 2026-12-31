# Frozen policy from the blind trial. Keep its original control flow.
from math import inf, isfinite


def solve(p):
    free = [i for i in range(len(p.start)) if i not in p.fixed]
    n = len(free)
    budget = p.remaining
    normal = "gradient" if p.gradient else "once"
    tight = "tight-gradient" if p.gradient else "tight"
    reserve = max(24, n * (5 if p.gradient else 9))
    up = abs(p.up)
    precision = max(p.precision or 0, 2.22e-16)
    best = accepted = None

    def run(method, source=None, cap=None, minuit=True):
        nonlocal best, accepted
        limit = min(p.remaining, cap) if cap is not None else p.remaining
        if limit <= 0:
            return {}
        start = None
        if source is not None:
            start = list(p.start)
            for i in free:
                lo, hi = p.bounds[i]
                start[i] = min(
                    hi if hi is not None else inf,
                    max(lo if lo is not None else -inf, source["x"][i]),
                )
        result = p.fit(method, start=start, limit=limit)
        value, x = result.get("fval"), result.get("x")
        if (
            value is not None
            and isfinite(value)
            and x is not None
            and all(t is not None and isfinite(t) for t in x)
        ):
            if best is None or value < best["fval"]:
                best = result
            if (
                minuit
                and result["valid"]
                and (accepted is None or value <= accepted["fval"])
            ):
                accepted = result
        return result

    def tolerance(value):
        return max(5e-14 * up, 2e-9 * abs(value), 4 * precision * max(abs(value), up))

    def settled(result):
        if result is None:
            return False
        value, edm = result["fval"], result.get("edm")
        return (p.residual and abs(value) <= 5e-14 * up) or (
            edm is not None
            and 0 <= edm <= tolerance(value)
            and not result.get("forced")
            and not result.get("above_edm")
        )

    first_cap = budget * 2 // 3 if budget >= 3 * reserve else budget
    residual_first = (
        p.residual and not p.gradient and n >= 12 and budget >= 32 * (n + 1)
    )
    if residual_first:
        run("least-squares", cap=budget // 2, minuit=False)
    first = run(normal, best, first_cap)
    if n == 0:
        return
    stuck = (
        accepted is not None
        and first.get("at_limit")
        and all(abs(first["x"][i] - p.start[i]) <= 0.02 * abs(p.step[i]) for i in free)
    )
    suspect = accepted is None or first.get("forced") or stuck
    if accepted is not None and settled(accepted) and not stuck:
        return
    if not suspect and p.remaining >= reserve:
        run(tight, best, max(reserve, min(budget // 3, p.remaining - reserve)))
        if settled(accepted):
            return
    extra = p.remaining - reserve
    if p.residual and not residual_first and extra >= max(40, 8 * (n + 1)):
        run("least-squares", None if stuck else best, extra, minuit=False)
    elif suspect and n <= 8 and p.remaining >= max(reserve, 40):
        run("simplex", None if stuck else best, extra if extra >= 40 else None)
    elif suspect and extra >= max(35, 7 * (n + 1)):
        run("lbfgsb", None if stuck else best, extra, minuit=False)
    better = best is not None and (
        accepted is None
        or best["fval"] < accepted["fval"] - tolerance(accepted["fval"])
    )
    if accepted is None and p.remaining > 0:
        run(normal if best is not None or p.gradient else "default", best)
        if accepted is not None and not settled(accepted) and p.remaining >= reserve:
            run(tight, accepted)
    elif better and p.remaining >= max(12, 2 * n):
        if p.remaining >= 2 * reserve:
            run(tight, best, p.remaining - reserve)
        if best["fval"] < accepted["fval"] - tolerance(accepted["fval"]):
            run(normal, best)
