"""One strict attempt for smooth objectives with no declared precision."""


def solve(p):
    if p.precision:
        p.fit("gradient" if p.gradient else "once")
    else:
        p.fit("tight-gradient" if p.gradient else "tight")
