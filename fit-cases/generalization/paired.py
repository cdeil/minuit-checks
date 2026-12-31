"""On residual problems, retain a direct fit as well as a fit from a least-squares seed."""


def solve(p):
    n = len(p.start) - len(p.fixed)
    reserve = 12 + 8 * n + n * (n - 1) // 2
    normal = "gradient" if p.gradient else "once"
    strict = "tight-gradient" if p.gradient else "tight"
    method = normal if p.precision or p.remaining < 2 * reserve else strict
    first = p.fit(method)
    if p.residual and not p.precision and p.remaining >= reserve + 4 * (n + 1):
        fit = p.fit("least-squares", limit=min(p.remaining - reserve, 200 * n))
        usable = fit["valid"] and fit["fval"] is not None and None not in fit["x"]
        if usable and p.fit(normal, start=fit["x"])["valid"]:
            return
    if not first["valid"] and p.remaining >= reserve:
        p.fit("default")
