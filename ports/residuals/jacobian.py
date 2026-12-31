"""Analytic model derivatives in the published NIST parameter order."""

import numpy as np
from scipy.special import expit


def nist_jacobian(name, entry):
    _, *xs = np.array(entry["rows"]).T
    x = xs[0] if len(xs) == 1 else xs
    return lambda p: jacobian(name, x, p)


def jacobian(name, x, p):
    a, b, *_ = p
    if name in ("Misra1a", "BoxBOD"):
        columns = [-np.expm1(-b * x), a * x * np.exp(-b * x)]
    elif name.startswith("Chwirut"):
        den = b + p[2] * x
        pred = np.exp(-a * x) / den
        columns = [-x * pred, -pred / den, -x * pred / den]
    elif name.startswith("Lanczos"):
        columns = []
        for amp, rate in zip(p[::2], p[1::2]):
            t = np.exp(-rate * x)
            columns.extend([t, -amp * x * t])
    elif name.startswith("Gauss"):
        t = np.exp(-b * x)
        columns = [t, -a * x * t]
        for amp, mean, width in (p[2:5], p[5:8]):
            z = (x - mean) / width
            t = np.exp(-(z**2))
            factor = 2 * amp * t * z / width
            columns.extend([t, factor, z * factor])
    elif name == "DanWood":
        t = x**b
        columns = [t, a * t * np.log(x)]
    elif name == "Misra1b":
        z = 1 + b * x / 2
        columns = [1 - z**-2, a * x / z**3]
    elif name == "Misra1c":
        z = np.sqrt(1 + 2 * b * x)
        columns = [1 - 1 / z, a * x / z**3]
    elif name == "Misra1d":
        z = 1 + b * x
        columns = [b * x / z, a * x / z**2]
    elif name in ("Kirby2", "Hahn1", "Thurber"):
        k = (len(p) + 1) // 2
        poly = np.polynomial.polynomial.polyval
        den = poly(x, [1, *p[k:]])
        pred = poly(x, p[:k]) / den
        columns = [x**i / den for i in range(k)]
        columns.extend(-pred * x**i / den for i in range(1, len(p) - k + 1))
    elif name == "Nelson":
        u, v = x
        t = np.exp(-p[2] * v)
        columns = [np.ones_like(u), -u * t, b * u * v * t]
    elif name == "MGH17":
        t, u = np.exp(-x * p[3]), np.exp(-x * p[4])
        columns = [np.ones_like(x), t, u, -b * x * t, -p[2] * x * u]
    elif name == "Roszman1":
        u = x - p[3]
        den = np.pi * (u**2 + p[2] ** 2)
        columns = [np.ones_like(x), -x, -u / den, -p[2] / den]
    elif name == "ENSO":
        t = 2 * np.pi * x / 12
        columns = [np.ones_like(x), np.cos(t), np.sin(t)]
        for period, c, d in (p[3:6], p[6:9]):
            t = 2 * np.pi * x / period
            sine, cosine = np.sin(t), np.cos(t)
            columns.extend([(c * sine - d * cosine) * t / period, cosine, sine])
    elif name == "MGH09":
        den = x**2 + p[2] * x + p[3]
        t = (x**2 + b * x) / den
        columns = [t, a * x / den, -a * t * x / den, -a * t / den]
    elif name == "MGH10":
        den = x + p[2]
        t = np.exp(b / den)
        columns = [t, a * t / den, -a * t * b / den**2]
    elif name in ("Rat42", "Rat43"):
        z = b - p[2] * x
        power = 1 if name == "Rat42" else 1 / p[3]
        logt = np.logaddexp(0.0, z)
        t = np.exp(-power * logt)
        slope = -a * t * power * expit(z)
        columns = [t, slope, -x * slope]
        if name == "Rat43":
            columns.append(a * t * logt / p[3] ** 2)
    elif name == "Eckerle4":
        z = (x - p[2]) / b
        t = np.exp(-0.5 * z**2) / b
        columns = [t, a * t * (z**2 - 1) / b, a * t * z / b]
    elif name == "Bennett5":
        z = b + x
        t = z ** (-1 / p[2])
        columns = [t, -a * t / (z * p[2]), a * t * np.log(z) / p[2] ** 2]
    else:
        raise KeyError(name)
    return np.column_stack(columns)
