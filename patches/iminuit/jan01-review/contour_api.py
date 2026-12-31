"""How often MnContours returns fewer points than requested, and what callers see.

Fits a correlated Gaussian with both parameters bounded, plus an ordinary
counting fit with limits, and draws the default contours.
"""

import warnings
from collections import Counter

import matplotlib

matplotlib.use("Agg")
import numpy as np
from matplotlib import pyplot as plt

from iminuit import Minuit

for size in (16, 100):
    points, outcome, coverage = Counter(), Counter(), []
    rng = np.random.default_rng(11)
    for _ in range(300):
        a, b = rng.normal(0, 1, 2)
        r = rng.uniform(-0.9, 0.9)

        def cost(x, y):
            u, v = x - a, y - b
            return (u * u - 2 * r * u * v + v * v) / (1 - r * r)

        m = Minuit(cost, 1, 1)
        m.limits = (0, None)  # for example two non-negative yields
        m.migrad()
        if not m.valid:
            continue
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            try:
                pts = m.mncontour("x", "y", size=size)
                n = len(pts)
                closed = n > 1 and np.array_equal(pts[0], pts[-1])
                k = n - 1 if closed else n
                points["complete" if k == size else "0" if k == 0 else "partial"] += 1
                if 0 < k < size:
                    coverage.append(k)
            except Exception as e:
                points[type(e).__name__] += 1
            fig = plt.figure()
            try:
                m.draw_mncontour("x", "y", size=size)
                outcome["drawn"] += 1
            except Exception as e:
                outcome[f"{type(e).__name__}: {str(e)[:45]}"] += 1
            plt.close(fig)
    q = np.percentile(coverage, (0, 25, 50, 75, 100)) if coverage else None
    print(f"size {size}: mncontour {dict(points)}, partial sizes {q}")
    print(f"  draw_mncontour {dict(outcome)}")
