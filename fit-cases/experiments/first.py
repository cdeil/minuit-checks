"""Keep one ordinary numerical MIGRAD result before trying to improve precision."""


def solve(p):
    initial = p.fit("once")
    n = len(p.start) - len(p.fixed)
    reserve = 12 + 8 * n + n * (n - 1) // 2
    if p.remaining < reserve:
        return
    if p.precision:
        if not initial["valid"]:
            p.fit("default")
        return
    if (
        initial["valid"]
        and initial["edm"] is not None
        and initial["edm"] < p.up * 1e-10
    ):
        return
    seed = initial.get("x") if initial["valid"] else None
    if p.residual and p.remaining >= reserve + 4 * (n + 1):
        fit = p.fit("least-squares", limit=min(p.remaining - reserve, 200 * n))
        if fit["valid"] and fit["fval"] is not None and None not in fit["x"]:
            seed = fit["x"]
    p.fit("tight-gradient" if p.gradient else "tight", start=seed)
