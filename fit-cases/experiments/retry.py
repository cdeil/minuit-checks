"""The ordinary iminuit retry mechanism, including its SIMPLEX fallback."""


def solve(p):
    p.fit("default")
