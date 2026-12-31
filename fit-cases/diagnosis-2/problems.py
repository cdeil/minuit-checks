"""Private problem generator. Give participants the packed files only.

Every problem is a source text with embedded data. Participants get the text as a
closed box together with a description. `exact` is the cost without rounding or noise, for the reference.
"""

import sys
from pathlib import Path
from pprint import pformat
from textwrap import dedent

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "dimensions"))
from cases import Case  # noqa: E402

REQUEST = """
Minimize the cost from `start` within `limits`. A rise of `errordef` defines one standard error.
Return the values, one symmetric standard error per parameter from the local curvature,
and the profile-likelihood interval (rise of `errordef`) for the parameter with index `interest`.
If the cost has no minimum at finite parameters, conclude "no_minimum"."""


class Problem:
    def __init__(self, role, about, data, cost, gradient, start, budget, **kw):
        self.role = role
        n = len(start)
        self.limits = kw.pop("limits", [(None, None)] * n)
        self.interest = kw.pop("interest", 0)
        self.up = kw.pop("up", 1.0)
        share = kw.pop("share", False)
        exact = kw.pop("exact", cost)
        hints = kw.pop("hints", [])
        kind = kw.pop("kind", "regular")
        assert not kw
        self.budget = budget
        head = "import numpy as np\n\n"
        for k, v in data.items():
            v = np.asarray(v)
            head += f"{k} = np.array({pformat(v.tolist(), width=100, compact=True)})\n"
        code = {
            k: dedent(v).strip() + "\n"
            for k, v in {"cost": cost, "gradient": gradient, "exact": exact}.items()
        }
        self.box = head + code["cost"] + ("\n" + code["gradient"] if share else "")
        self.public = {
            "description": dedent(about).strip() + "\n" + REQUEST,
            "start": [float(v) for v in start],
            "limits": self.limits,
            "errordef": self.up,
            "interest": self.interest,
            "budget": budget,
            "has_gradient": share,
        }
        space, hidden = {}, {}
        exec(self.box, space)
        exec(head + code["gradient"] + "\n" + code["exact"], hidden)
        self.case = Case(
            "trial",
            n,
            hidden["cost"],
            hidden["gradient"],
            start,
            self.up,
            f=space["cost"],
            limits=self.limits,
            kind=kind,
            hints=hints,
        )


QUADRATIC = """
def cost(x):
    d = np.asarray(x) - center
    return d @ weight @ d
"""
QUADRATIC_GRADIENT = """
def gradient(x):
    return 2 * weight @ (np.asarray(x) - center)
"""


def equal(n, rho):
    p = np.eye(n) - rho / (1 + (n - 1) * rho)
    return p / (1 - rho)


def quadratic(r, role, about, weight, start, budget, **kw):
    n = len(weight)
    center = kw.pop("center", r.uniform(1, 2, n))
    return Problem(
        role,
        about,
        {"center": center, "weight": weight},
        QUADRATIC,
        QUADRATIC_GRADIENT,
        start,
        budget,
        **kw,
    )


def build(seed):
    """Fifteen problems in a fixed order. Shuffle before handing them out."""
    r = np.random.default_rng([seed, 20])
    out = {}

    n = 100
    y = r.poisson(np.exp(2.5 + np.cumsum(r.normal(0, 0.05, n))))
    out["smooth-rate"] = Problem(
        "errors",
        "Counts in 100 consecutive bins. The log-rates follow a random walk.",
        {"counts": y},
        """
        def cost(x):
            d = np.diff(x) / 0.05
            return np.sum(np.exp(x)) - counts @ x + 0.5 * d @ d
        """,
        """
        def gradient(x):
            d = np.diff(x) / 0.05**2
            return np.exp(x) - counts + np.r_[0, d] - np.r_[d, 0]
        """,
        [0] * n,
        60_000,
        up=0.5,
        interest=50,
        share=True,
    )

    n = 10
    w = np.eye(n)
    for i in range(0, n, 2):
        w[i : i + 2, i : i + 2] = 1e4 + np.eye(2) * 1e-6
    out["sums"] = quadratic(
        r,
        "errors",
        "Ten calibration constants. The sums of neighbours are measured well, "
        "the constants themselves only through a weak prior.",
        w,
        [0] * n,
        8000,
    )
    out["common-shift"] = quadratic(
        r,
        "minimum",
        "Twenty measurements that share a dominant common uncertainty.",
        equal(20, 1 - 1e-6),
        [0] * 20,
        12_000,
    )

    z = r.normal(size=(40, 2)).round(6)
    out["classes"] = Problem(
        "no minimum",
        "Logistic regression of a yes/no outcome on two features.",
        {"features": z, "outcome": np.where(z @ [1, 1.3] > 0, 1, -1)},
        """
        def cost(x):
            return np.sum(np.logaddexp(0, -outcome * (features @ x)))
        """,
        """
        def gradient(x):
            m = np.clip(outcome * (features @ x), -700, 700)
            return -features.T @ (outcome / (1 + np.exp(m)))
        """,
        [0, 0],
        3000,
        up=0.5,
        kind="none",
    )

    n = 2
    k = r.uniform(1e9, 1e10, n)
    center = r.uniform(1, 2, n)
    out["simulation"] = Problem(
        "noise",
        "The cost comes from a simulation. Repeated calls return the same value.",
        {"center": center, "weight": equal(n, 0.3), "key": k},
        """
                def cost(x):
                    d = np.asarray(x) - center
                    return d @ weight @ d + 1e-3 * np.sin(key @ x)
                """,
        QUADRATIC_GRADIENT,
        [0] * n,
        3000,
        exact=QUADRATIC,
    )

    n, m = 10, 400
    s = r.normal(size=(m, n)).round(5)
    s[:, 0] = 1
    y = (s @ np.linspace(1, 2, n) + 100 * s[:, 0] + r.normal(size=m)).round(4)
    out["regression"] = Problem(
        "noise",
        "Linear regression with unit errors, evaluated on a device with 32-bit floats.",
        {"design": s, "reading": y},
        """
        def cost(x):
            d = np.float32(reading) - np.float32(design) @ np.float32(x)
            return np.dot(d, d)
        """,
        """
        def gradient(x):
            return -2 * design.T @ (reading - design @ x)
        """,
        [90] + [0] * (n - 1),
        10_000,
        exact="""
        def cost(x):
            d = reading - design @ x
            return d @ d
        """,
    )

    n = 10
    t = np.linspace(0, n - 1, 5 * n)
    a = np.maximum(0, 1 - np.abs(t[:, None] - np.arange(n))).round(10)
    out["nodes"] = Problem(
        "not a number",
        "Counts with a rate interpolated between ten nodes.",
        {"basis": a, "counts": r.poisson(a @ r.uniform(3, 30, n)) + 1},
        """
        def cost(x):
            mu = basis @ x
            return np.sum(mu) - counts @ np.log(mu)
        """,
        """
        def gradient(x):
            return basis.T @ (1 - counts / (basis @ x))
        """,
        [100] * n,
        5000,
        up=0.5,
    )

    t = np.linspace(0, 10, 60).round(6)
    f0 = r.uniform(1.2, 1.4)
    y = (2 * np.sin(f0 * 2 * np.pi * t) + r.normal(0, 0.5, 60)).round(5)
    out["oscillation"] = Problem(
        "basin",
        "A sinusoid x[1] sin(2 pi x[0] t) + x[2] cos(2 pi x[0] t) with errors of 0.5. "
        "The start is a rough guess of the frequency.",
        {"time": t, "reading": y},
        """
        def cost(x):
            w = x[0] * 2 * np.pi * time
            return np.sum(((reading - x[1] * np.sin(w) - x[2] * np.cos(w)) / 0.5) ** 2)
        """,
        """
        def gradient(x):
            w = x[0] * 2 * np.pi * time
            d = -8 * (reading - x[1] * np.sin(w) - x[2] * np.cos(w))
            slope = (x[1] * np.cos(w) - x[2] * np.sin(w)) * 2 * np.pi * time
            return np.array([d @ slope, d @ np.sin(w), d @ np.cos(w)])
        """,
        [f0 - 0.35, 1, 0.5],
        3000,
        limits=[(0.5, 2.5), (None, None), (None, None)],
        hints=[[f0, 2, 0]],
    )

    p0 = r.uniform(3.5, 6.5)
    y = (5 * np.exp(-0.5 * ((t - p0) / 0.6) ** 2) + r.normal(0, 1, 60)).round(5)
    out["line"] = Problem(
        "basin",
        "A Gaussian line with amplitude x[0], position x[1] and width x[2] in data "
        "with unit errors.",
        {"position": t, "reading": y},
        """
        def cost(x):
            r = reading - x[0] * np.exp(-0.5 * ((position - x[1]) / x[2]) ** 2)
            return r @ r
        """,
        """
        def gradient(x):
            z = (position - x[1]) / x[2]
            e = np.exp(-0.5 * z * z)
            d = -2 * (reading - x[0] * e)
            return np.array([d @ e, d @ (e * z) * x[0] / x[2], d @ (e * z * z) * x[0] / x[2]])
        """,
        [3, p0 - 4 if p0 > 5 else p0 + 4, 0.5],
        3000,
        limits=[(None, None), (0, 10), (0.05, 5)],
        interest=1,
        hints=[[5, p0, 0.6]],
    )

    n = 4
    c = r.uniform(4, 6, n // 2)
    out["parabola"] = Problem(
        "valley",
        "Pairs (a, b) in which b follows c a^2 closely.",
        {"c": c},
        """
        def cost(x):
            a, b = x[0::2], x[1::2]
            return a @ a + np.sum((10 * (b - c * a * a)) ** 2)
        """,
        """
        def gradient(x):
            a, b = x[0::2], x[1::2]
            d = b - c * a * a
            return np.column_stack((2 * a - 400 * a * c * d, 200 * d)).ravel()
        """,
        [3, 1] * (n // 2),
        10_000,
        interest=1,
        share=True,
    )

    # Clean controls. Two of them look suspicious.
    out["plain"] = quadratic(
        r,
        "control",
        "Ten parameters with moderate correlations.",
        equal(10, 0.3),
        [0] * 10,
        3000,
    )
    n = 10
    b, w = r.uniform(0.5, 4, n - 1), r.uniform(0.5, 1.5, n - 1).round(4)
    out["on-off"] = Problem(
        "control",
        "A signal x[0] seen with known weights over nine backgrounds x[1:]. Each "
        "background has its own measurement with twice the exposure.",
        {"weight": w, "on": r.poisson(3 * w + b) + 1, "off": r.poisson(2 * b) + 1},
        """
        def cost(x):
            mu, nu = x[0] * weight + x[1:], 2 * x[1:]
            return np.sum(mu) + np.sum(nu) - on @ np.log(mu) - off @ np.log(nu)
        """,
        """
        def gradient(x):
            a, c = 1 - on / (x[0] * weight + x[1:]), 2 - off / x[1:]
            return np.r_[a @ weight, a + c]
        """,
        [1] * n,
        6000,
        up=0.5,
        limits=[(0, None)] * n,
    )
    n, m = 10, 120
    s = r.normal(size=(m, n)).round(5)
    out["outliers"] = Problem(
        "control",
        "Linear regression with heavy-tailed errors (Student t, 2 degrees of freedom).",
        {
            "design": s,
            "reading": (s @ np.linspace(1, 2, n) + r.standard_t(2, m)).round(5),
        },
        """
        def cost(x):
            return 1.5 * np.sum(np.log(1 + (reading - design @ x) ** 2 / 2))
        """,
        """
        def gradient(x):
            d = reading - design @ x
            return -3 * design.T @ (d / (2 + d * d))
        """,
        [0] * n,
        5000,
        up=0.5,
    )
    out["nanometres"] = quadratic(
        r,
        "control",
        "Three lengths in metres with nanometre errors.",
        np.diag(1e18 / np.array([1.0, 4.0, 9.0])),
        [0] * 3,
        2000,
        center=5e-9 * r.uniform(1, 2, 3),
    )
    center = r.uniform(1, 2, 3)
    out["constant"] = Problem(
        "control",
        "A cost that includes a large constant.",
        {"center": center, "weight": equal(3, 0.3)},
        """
        def cost(x):
            d = np.asarray(x) - center
            return 1e11 + d @ weight @ d
        """,
        QUADRATIC_GRADIENT,
        [0] * 3,
        2000,
        exact=QUADRATIC,
    )
    return out
