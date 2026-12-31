"""Keep the original start when a gradient is available, otherwise use residuals."""


def solve(p):
    n = len(p.start) - len(p.fixed)
    reserve = 12 + 8 * n + n * (n - 1) // 2
    normal = "gradient" if p.gradient else "once"
    strict = "tight-gradient" if p.gradient else "tight"
    method = normal if p.precision or p.remaining < 2 * reserve else strict
    if (
        p.residual
        and not p.gradient
        and not p.precision
        and p.remaining >= reserve + 4 * (n + 1)
    ):
        fit = p.fit("least-squares", limit=min(p.remaining - reserve, 200 * n))
        if fit["valid"] and fit["fval"] is not None and None not in fit["x"]:
            result = p.fit("once", start=fit["x"])
        else:
            result = p.fit("once")
    else:
        result = p.fit(method)
    if not result["valid"] and p.remaining >= reserve:
        p.fit("default")
