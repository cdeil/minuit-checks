"""Compare the area of partial MnContours polygons with the exact region."""

import warnings

import numpy as np

from iminuit import Minuit

warnings.simplefilter("ignore")
rng = np.random.default_rng(11)
rows = []
for _ in range(300):
    a, b = rng.normal(0, 1, 2)
    r = rng.uniform(-0.9, 0.9)

    def cost(x, y):
        u, v = x - a, y - b
        return (u * u - 2 * r * u * v + v * v) / (1 - r * r)

    m = Minuit(cost, 1, 1)
    m.limits = (0, None)
    m.migrad()
    pts = m.mncontour("x", "y", size=100)
    if len(pts) > 1 and np.array_equal(pts[0], pts[-1]):
        pts = pts[:-1]
    if len(pts) < 3:
        continue
    g = np.linspace(0, 8, 1601)
    x, y = np.meshgrid(g, g)
    exact = np.sum(cost(x, y) - m.fval < 2.278868566) * (g[1] - g[0]) ** 2
    x, y = pts.T
    area = 0.5 * abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))
    rows.append((len(pts), area / exact))
rows = np.array(rows)
for label, ma in (("complete", rows[:, 0] == 100), ("partial", rows[:, 0] < 100)):
    q = np.percentile(rows[ma, 1], (0, 10, 50, 90, 100))
    print(label, ma.sum(), "polygon area / exact area, percentiles 0 10 50 90 100:", q.round(3))
    print("   within 10%:", np.mean(abs(rows[ma, 1] - 1) < 0.1).round(3))
