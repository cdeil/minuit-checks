"""Use residual structure where a short warm start leaves room for a Minuit check."""


def solve(p):
    n = len(p.start) - len(p.fixed)
    method = "gradient" if p.gradient else "once"
    strict = "tight-gradient" if p.gradient else "tight"
    # Allow for diagonal stencils, mixed second differences and overhead.
    reserve = 12 + 8 * n + n * (n - 1) // 2
    seed = None
    if p.residual and not p.precision and p.remaining >= reserve + 4 * (n + 1):
        fit = p.fit("least-squares", limit=min(p.remaining - reserve, 200 * n))
        if fit["valid"] and fit["fval"] is not None and None not in fit["x"]:
            seed = fit["x"]
    if seed is not None or p.precision or p.remaining < 2 * reserve:
        fit = p.fit(method, start=seed)
    else:
        fit = p.fit(strict)
    if not fit["valid"] and p.remaining >= reserve:
        p.fit("default")
