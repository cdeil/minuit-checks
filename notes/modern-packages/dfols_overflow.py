import numpy as np
import dfols

x = np.arange(1.0, 251.0)
y = 100 * np.exp(-0.01 * x)


def residuals(p):
    return p[0] * np.exp(-p[1] * x) - y


print(dfols.solve(residuals, np.array([97.0, 0.009])))
