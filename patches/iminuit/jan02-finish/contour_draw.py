"""How many MnContours results are drawn, warned about and accurate, 300 fits.

Same fits as contour_area.py: two correlated parameters with a lower limit of 0.
"""

import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from iminuit import Minuit

rng = np.random.default_rng(11)
g = np.linspace(0, 8, 1601)
gx, gy = np.meshgrid(g, g)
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
    exact = np.sum(cost(gx, gy) - m.fval < 2.278868566) * (g[1] - g[0]) ** 2
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        try:
            m.draw_mncontour("x", "y", size=100)
            drawn = "drawn"
        except Exception as e:
            drawn = type(e).__name__
        plt.close("all")
    warned = any("points" in str(i.message) for i in w)
    warnings.simplefilter("ignore")
    ratio = []
    for experimental in (False, True):
        pts = np.reshape(m.mncontour("x", "y", experimental=experimental), (-1, 2))
        x, y = pts.T
        area = 0.5 * abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))
        ratio.append(area / exact)
        if not experimental:
            n = max(len(pts) - 1, 0)
    rows.append((drawn, warned, n, *ratio))
for d in sorted({r[0] for r in rows}):
    print(d, sum(r[0] == d for r in rows), "| with a warning", sum(r[0] == d and r[1] for r in rows))
print("points | fits | median area / exact | within 10 % | experimental=True within 10 %")
for lo, hi in ((0, 0), (1, 4), (5, 99), (100, 100)):
    q = np.array([r[3:] for r in rows if lo <= r[2] <= hi])
    if len(q):
        print(f"{lo} to {hi}", len(q), f"{np.median(q[:, 0]):.3f}",
              *(int(np.sum(abs(q[:, i] - 1) < 0.1)) for i in (0, 1)), sep=" | ")
