"""Standalone nonlinear fits with closed-form or constructive objective targets."""

import numpy as np
from scipy.special import expit, logsumexp, xlogy

from cases import Case


def squared(residual):
    def objective(p):
        r = residual(p)
        return r @ r

    return objective


def replicate(model, solution, noise):
    """Two readings per input with an exactly specified mean."""
    mean = model(np.asarray(solution))
    observed = np.array([mean + noise, mean - noise])

    def residual(p):
        return (model(p) - observed).ravel()

    def gradient(p):
        predicted, jacobian = model(p, with_jacobian=True)
        return 2 * jacobian.T @ ((predicted - observed).sum(axis=0))

    return residual, gradient, 2 * (noise @ noise)


def oscillation():
    for n, frequency in ((16, 0.077), (23, 0.181), (32, 0.307)):
        times = 2 * np.pi * np.arange(n)

        def sinusoid(p, with_jacobian=False, times=times):
            base, cosine, sine, freq = p
            cos = np.cos(freq * times)
            sin = np.sin(freq * times)
            prediction = base + cosine * cos + sine * sin
            if not with_jacobian:
                return prediction
            jacobian = np.column_stack(
                (np.ones_like(times), cos, sin, times * (sine * cos - cosine * sin))
            )
            return prediction, jacobian

        sol = [0.3, 0.9, -0.5, frequency]
        noise = np.random.default_rng(n).normal(0, 0.12, n)
        r, g, target = replicate(sinusoid, sol, noise)
        starts = (
            ("near", 0.8, -0.4, frequency + 0.006, (0.01, 0.49)),
            ("far", 0.8, -0.4, 0.48 - frequency, (0.01, 0.49)),
            ("zero", 0.0, 0.0, 0.22, (0.01, 0.49)),
            ("alias", 0.9, 0.5, 1 - frequency + 0.004, (0.01, 0.99)),
        )
        for label, a, b, freq, limits in starts:
            yield Case(
                f"holdout/oscillation/{n}/{label}",
                squared(r),
                [0.0, a, b, freq],
                [0.2, 0.2, 0.2, 0.015],
                target,
                0.002,
                grad=g,
                bounds=[(None, None)] * 3 + [limits],
                residual=r,
                solution=sol,
                identifiable=label != "alias",
            )


def double_decay():
    for n, fast in ((8, 1.4), (14, 0.55), (24, 0.27)):
        times = np.arange(n, dtype=float)

        def decay(p, with_jacobian=False, times=times):
            a, b, slow, fast = p
            es, ef = np.exp(-slow * times), np.exp(-fast * times)
            prediction = a * es + b * ef
            if not with_jacobian:
                return prediction
            return prediction, np.column_stack(
                (es, ef, -times * a * es, -times * b * ef)
            )

        sol = [1.25, 0.75, 0.14, fast]
        noise = np.random.default_rng(n).normal(0, 0.025, n)
        r, g, target = replicate(decay, sol, noise)
        starts = (
            ("near", [1.1, 0.9, 0.13, 1.1 * fast]),
            ("merged", [1.0, 1.0, 0.4, 0.4]),
            ("reversed", [0.8, 1.2, 1.1 * fast, 0.13]),
            ("edge", [2.4, 0.0, 0.0, 2.8]),
        )
        for label, start in starts:
            yield Case(
                f"holdout/double-decay/{n}/{label}",
                squared(r),
                start,
                [0.2, 0.2, 0.04, 0.04],
                target,
                0.0002,
                grad=g,
                bounds=[(0.0, 4.0)] * 2 + [(0.0, 3.0)] * 2,
                residual=r,
                solution=sol,
                identifiable=False,
            )


def dose_response():
    for n, units, shape in ((6, 1.0, 2.4), (11, 1e-6, 1.35), (17, 1e6, 0.8)):
        log_dose = np.linspace(-4.0, 4.0, n)

        def hill(p, with_jacobian=False, log_dose=log_dose, units=units):
            base, rise, midpoint, shape = p
            offset = log_dose - np.log(midpoint / units)
            fraction = expit(shape * offset)
            prediction = base + rise * fraction
            if not with_jacobian:
                return prediction
            slope = rise * fraction * (1 - fraction)
            jacobian = np.column_stack(
                (
                    np.ones_like(fraction),
                    fraction,
                    -slope * shape / midpoint,
                    slope * offset,
                )
            )
            return prediction, jacobian

        sol = [0.25, 2.0, units, shape]
        noise = np.random.default_rng(n).normal(0, 0.06, n)
        r, g, target = replicate(hill, sol, noise)
        starts = [
            ("near", [0.1, 1.7, 0.8 * units, 1.0], 0.4 * units),
            ("saturated", [1.0, 0.3, 150 * units, 6.0], 2.0 * units),
        ]
        if units != 1.0:
            starts.append(("absolute-step", starts[0][1].copy(), 0.4))
        for label, start, step in starts:
            yield Case(
                f"holdout/dose-response/{n}/{label}",
                squared(r),
                start,
                [0.15, 0.2, step, 0.3],
                target,
                0.001,
                grad=g,
                bounds=[
                    (-5.0, 5.0),
                    (0.0, 5.0),
                    (0.001 * units, 200 * units),
                    (0.08, 12.0),
                ],
                residual=r,
                solution=sol,
            )


def binomial_power():
    for label, numbers, counts in (
        ("strong", (9, 12), (4, 11)),
        ("weak", (15, 9), (4, 3)),
        ("pooled", (6, 8), (4, 1)),
        ("rare", (23, 5), (1, 4)),
    ):
        totals = np.array(numbers)
        successes = np.array(counts)
        rates = successes / totals
        if rates[1] < rates[0]:
            rates[:] = successes.sum() / totals.sum()
        logits = np.log(rates / (1 - rates))
        sol = [logits[0], np.sqrt(logits[1] - logits[0])]
        target = -np.sum(xlogy(successes, rates) + xlogy(totals - successes, 1 - rates))

        def loss(p, totals=totals, successes=successes):
            base, intensity = p
            eta = np.array([base, base + intensity**2])
            return totals @ np.logaddexp(0.0, eta) - successes @ eta

        def gradient(p, totals=totals, successes=successes):
            base, intensity = p
            diff = totals * expit([base, base + intensity**2]) - successes
            return np.array([diff.sum(), 2 * intensity * diff[1]])

        for start_name, start in (
            ("near", [0.0, 0.9]),
            ("flat", [0.0, 0.0]),
            ("far", [-7.0, 3.5]),
        ):
            yield Case(
                f"holdout/binomial-power/{label}/{start_name}",
                loss,
                start,
                [0.2, 0.1],
                target,
                0.0005,
                grad=gradient,
                bounds=[(None, None), (0.0, 6.0)],
                up=0.5,
                solution=sol,
            )


def survival():
    for label, seed, censor, units in (
        ("none", 14, 0.02, 1.0),
        ("few", 44, 0.4, 1e-7),
        ("some", 67, 1.4, 1e7),
        ("many", 19, 3.5, 1.0),
    ):
        times = np.random.default_rng(seed).exponential(1.0, size=12)
        events = np.count_nonzero(times < censor)
        exposure = np.minimum(times, censor).sum()
        hazard = events / exposure
        target = events - xlogy(events, hazard)

        def loss(p, units=units, exposure=exposure, events=events):
            rate = p[0] / units
            return exposure * rate - xlogy(events, rate)

        for start_name, rate, step in (("typical", 1.0, 0.1), ("extreme", 12.0, 1e-5)):
            yield Case(
                f"holdout/survival/{label}/{start_name}",
                loss,
                [rate * units],
                [step * units],
                target,
                0.0005,
                bounds=[(0.0, 20 * units)],
                up=0.5,
                solution=[hazard * units],
            )


def multinomial():
    for n in (4, 16, 40, 100):
        rng = np.random.default_rng(n)
        probability = np.geomspace(1.0, 1e-3, n)
        probability /= probability.sum()
        counts = 1 + rng.multinomial(8 * n, probability)
        total = counts.sum()
        target = -counts @ np.log(counts / total)
        initial = rng.uniform(-5.0, 5.0, n)
        initial[-1] = 0.0
        for scaled in (False, True):
            units = np.geomspace(1e-5, 1e5, n) if scaled else np.ones(n)

            def loss(p, units=units, total=total, counts=counts):
                eta = p / units
                return total * logsumexp(eta) - counts @ eta

            def gradient(p, units=units, total=total, counts=counts):
                eta = p / units
                fraction = np.exp(eta - logsumexp(eta))
                return (total * fraction - counts) / units

            label = "scaled" if scaled else "plain"
            yield Case(
                f"holdout/multinomial/{n}/{label}",
                loss,
                (initial * units).tolist(),
                (0.2 * units).tolist(),
                target,
                0.002,
                grad=gradient,
                fixed=(n - 1,),
                up=0.5,
                solution=(units * np.log(counts / counts[-1])).tolist(),
            )


def coupled_channels():
    for first, second in ((4, 7), (0, 3), (6, 0)):
        counts = np.array([first, second])
        target = counts.sum() - xlogy(counts, counts).sum()

        def loss(p, counts=counts):
            a, contrast = p
            means = np.array([a, a + contrast])
            # The feasible wedge is tilted relative to the parameter axes.
            if np.any(means < 0):
                return np.inf
            return means.sum() - xlogy(counts, means).sum()

        for label, start, step in (
            ("balanced", [3.0, 0.1], [0.2, 0.2]),
            ("wall", [6.0, -5.9998], [0.3, 0.3]),
            ("broad", [40.0, 5.0], [4.0, 4.0]),
        ):
            yield Case(
                f"holdout/coupled-channels/{first}-{second}/{label}",
                loss,
                start,
                step,
                target,
                0.002,
                bounds=[(0.0, None), (None, None)],
                up=0.5,
                solution=[float(first), float(second - first)],
            )


def chained_calibration():
    for n in (5, 12, 35, 100):
        rng = np.random.default_rng(n)
        z_true = rng.uniform(-1.0, 1.0, n)
        z_initial = rng.normal(0.5, 0.3, n)
        for label, exponent, overlap in (("plain", 0, 0.45), ("mixed", 5, 0.98)):
            units = np.geomspace(10.0**-exponent, 10.0**exponent, n)
            reference = np.logaddexp(0.0, z_true)
            observed = reference.copy()
            observed[1:] += overlap * reference[:-1]

            def residual(p, units=units, observed=observed, overlap=overlap):
                level = np.logaddexp(0.0, p / units)
                r = level - observed
                r[1:] += overlap * level[:-1]
                return r

            def gradient(p, r=residual, units=units, overlap=overlap):
                g = 2 * r(p)
                g[:-1] += overlap * g[1:]
                return g * expit(p / units) / units

            yield Case(
                f"holdout/chained-calibration/{n}/{label}",
                squared(residual),
                (z_initial * units).tolist(),
                (0.15 * units).tolist(),
                atol=0.0005,
                grad=gradient,
                residual=residual,
                solution=(z_true * units).tolist(),
            )


def resolution():
    # Matched models with two implementations of a small logarithmic response.
    for increment in (2.0**-25, 2.0**-38, 2.0**-49):
        for stable in (True, False):

            def response(p, stable=stable, increment=increment):
                signal = increment * p[0]
                value = np.log1p(signal) if stable else np.log(1 + signal)
                return value / increment

            center = response([0.75])

            def residual(p, response=response, center=center):
                return np.array([response(p) - center])

            yield Case(
                f"holdout/resolution/{int(-np.log2(increment))}/{'stable' if stable else 'naive'}",
                squared(residual),
                [1.3],
                [0.08],
                atol=0.0005,
                bounds=[(0.0, 2.2)],
                residual=residual,
                solution=[0.75],
                xtol=0.05,
                identifiable=stable,
            )

    for power in (11, 15, 18):
        offset = np.float32(2**power)
        for center in (True, False):

            def loss(p, offset=offset, center=center):
                x, y = np.asarray(p, dtype=np.float32)
                rss = (x - np.float32(0.75)) ** 2 + (y - x**2) ** 2
                return rss if center else offset + rss

            yield Case(
                f"holdout/resolution/f32-{power}/{'centered' if center else 'offset'}",
                loss,
                [1.5, 1.1],
                [0.2, 0.2],
                float(0 if center else offset),
                0.002,
                precision=1e-7,
                solution=[0.75, 0.5625],
                xtol=0.05,
                identifiable=center,
            )


def suite():
    """Yield fresh cases in the same format as the main fit collection."""
    for family in (
        oscillation,
        double_decay,
        dose_response,
        binomial_power,
        survival,
        multinomial,
        coupled_channels,
        chained_calibration,
        resolution,
    ):
        yield from family()
