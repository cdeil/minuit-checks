# Frozen policy from the blind trial. Keep its original control flow.
# ruff: noqa: SIM102
import math


def solve(p):
    fixed = set(p.fixed)
    free = [i for i in range(len(p.start)) if i not in fixed]
    n = len(free)
    if not n:
        p.fit("once")
        return
    precision = p.precision or 2.22e-16
    normal = "gradient" if p.gradient else "once"
    tight = "tight-gradient" if p.gradient else "tight"
    preferred = tight if precision <= 1e-8 else normal
    reserve = 6 * n + 30
    best = accepted = None

    def seed():
        return None if best is None else best["x"]

    def fit(method, start=None, limit=None):
        nonlocal best, accepted
        if p.remaining < 1:
            return {}
        if start is not None:
            start = list(start)
            for i, (lower, upper) in enumerate(p.bounds):
                if i in fixed:
                    start[i] = p.start[i]
                else:
                    if lower is not None:
                        start[i] = max(lower, start[i])
                    if upper is not None:
                        start[i] = min(upper, start[i])
        result = p.fit(method, start=start, limit=limit)
        point, value = result.get("x"), result.get("fval")
        if (
            point is not None
            and value is not None
            and all(x is not None and math.isfinite(x) for x in point)
        ):
            if best is None or value < best["fval"]:
                best = result
            if method not in ("least-squares", "lbfgsb") and result["valid"]:
                if accepted is None or value < accepted["fval"]:
                    accepted = result
        return result

    def settled():
        if accepted is None:
            return False
        value = abs(accepted["fval"])
        if p.residual and value == 0:
            return True
        noise = 8 * precision * max(value, p.up)
        target = max(noise, min(5e-10 * p.up, 1e-7 * value))
        edm = accepted.get("edm")
        return edm is not None and 0 <= edm <= target and not accepted.get("forced")

    residual_first = (
        p.residual and not p.gradient and n >= 10 and p.remaining >= 25 * n + 90
    )
    if residual_first:
        fit("least-squares", limit=min(2 * p.remaining // 3, p.remaining - reserve))
    initial = preferred if n < 8 or p.remaining >= 10 * n + 50 else normal
    cap = p.remaining - reserve if p.remaining >= 3 * reserve else None
    first = fit(initial, seed(), cap)
    if settled() or p.remaining < reserve:
        return
    if accepted is None and best is not None and not first.get("call_limit"):
        fit(normal, seed(), reserve if p.remaining >= 3 * reserve else None)
    elif accepted is not None and initial == normal and preferred == tight:
        fit(tight, seed(), reserve if p.remaining >= 3 * reserve else None)
    if settled() or p.remaining < reserve:
        return
    if p.residual and not residual_first and p.remaining >= 2 * reserve:
        prior = best
        fit("least-squares", seed(), p.remaining - reserve)
        if best is not prior or accepted is None:
            fit(preferred if accepted is not None else normal, seed())
    elif accepted is None or first.get("above_edm") or first.get("forced"):
        if n <= 8:
            fit("simplex", seed())
        elif p.remaining >= 2 * reserve:
            fit("lbfgsb", seed(), p.remaining - reserve)
            fit(normal, seed())
        elif accepted is None:
            fit(normal, seed())
    elif preferred == tight and (accepted.get("edm") or 0) > 0.02 * abs(
        accepted["fval"]
    ):
        fit(tight, seed())
