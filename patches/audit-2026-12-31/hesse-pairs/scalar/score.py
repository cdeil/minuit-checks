import numpy as np


def load(v):
    a = np.genfromtxt(v + ".dat", skip_header=1)
    assert a.shape == (189000, 14), a.shape
    assert np.array_equal(a[:, 0], np.arange(len(a)))
    return a


def good(a):
    return (a[:, 10] == 3) & (a[:, 11] == 1) & (abs(a[:, 9] - 1) < 0.02)


b = load("base")
m = good(b)
for v in ["base", "compare", "shrink", "shrinklarge", "adapt", "mild"]:
    a = load(v)
    assert np.array_equal(a[:, :9], b[:, :9])
    g = good(a)
    for k, j in [
        ("all", np.full(len(a), True)),
        (
            "simple",
            (a[:, 3] >= 0.1) & (a[:, 4] <= 100) & (a[:, 5] <= 1e5) & (a[:, 7] <= 10),
        ),
    ]:
        print(
            v,
            k,
            np.sum(j),
            np.sum(j & g),
            np.sum(j & ~m & g),
            np.sum(j & m & ~g),
            np.sum(j & ~g & (a[:, 10] == 3)),
            np.sum(j & (a[:, 13] == 1)),
            int(np.sum(a[j, 12])),
        )
