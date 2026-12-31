"""A single attempt with the supplied gradient when available."""


def solve(p):
    p.fit("gradient" if p.gradient else "once")
