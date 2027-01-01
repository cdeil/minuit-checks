"""Published test problems for local minimizers, in one form.

    from testsets import problems
    for p in problems(["cutest-lsq", "cutest-general", "more-wild", "cartis-roberts", "neutron-muon"]):
        p.f(p.x0), p.g(p.x0), p.r and p.r(p.x0), p.lo, p.hi, p.fbest

Get the data with fetch.sh, and set TESTSETS_DATA to its folder. Needs NumPy and SciPy.
For least-squares problems f is the sum of r**2, without the
factor 1/2 of scipy.optimize.least_squares, so that errordef is 1.
"""

import importlib
import json
import os
import re
import sys
import warnings
from collections.abc import Callable
from dataclasses import dataclass
from functools import cache, partial
from pathlib import Path

import numpy as np
from scipy.special import erfc, erfcx

DATA = Path(os.environ.get("TESTSETS_DATA", "."))
HERE = Path(__file__).parent
MAX_DIM = 50
SETS = ["cutest-lsq", "cutest-general", "more-wild", "cartis-roberts", "neutron-muon"]


@dataclass
class Problem:
    name: str
    source: str
    f: Callable  # value
    x0: np.ndarray
    g: Callable | None = None  # gradient
    h: Callable | None = None  # second derivatives
    r: Callable | None = None  # residuals
    j: Callable | None = None  # derivatives of the residuals, shape (points, parameters)
    lo: np.ndarray | None = None  # limits, with -inf and inf where there is none
    hi: np.ndarray | None = None
    fstart: float | None = None  # published value at the start
    fdoc: float | None = None  # published minimum
    fbest: float | None = None  # lowest value known: from the collection or from verify.py
    xbest: np.ndarray | None = None
    local: list | None = None  # higher minima where a solver of verify.py stopped from x0
    status: str = ""  # result of verify.py: "ok", or what is special

    @property
    def dim(self):
        return len(self.x0)

    @property
    def points(self):
        return None if self.r is None else len(self.r(self.x0))


def quiet(f, bad):
    """Return bad where the function is not defined, and do not print warnings."""

    def g(x):
        with warnings.catch_warnings(), np.errstate(all="ignore"):
            warnings.simplefilter("ignore")
            try:
                return f(np.asarray(x, float))
            except (ArithmeticError, ValueError):
                return bad(x) if callable(bad) else bad

    return g


def from_residuals(name, source, r, j, x0, **kw):
    x0 = np.array(x0, float)
    n = len(r(x0))
    r = quiet(r, lambda x: np.full(n, np.inf))
    j = j and quiet(j, lambda x: np.full((n, len(x0)), np.nan))
    f = quiet(lambda x: float(np.sum(r(x) ** 2)), np.inf)
    return Problem(name, source, f, x0, r=r, j=j, g=j and (lambda x: 2 * j(x).T @ r(x)), **kw)


def finish(p, lo, hi):
    """Remove fixed parameters, and keep the limits only if there are any."""
    free = lo < hi
    if not free.all():
        full = np.where(free, 0.0, lo)

        def put(x):
            y = full.copy()
            y[free] = x
            return y

        cut = lambda f, s: f and (lambda x: f(put(x))[s])  # noqa: E731
        p.g, p.j = cut(p.g, free), cut(p.j, (slice(None), free))
        p.h = cut(p.h, np.ix_(free, free))
        p.r = (lambda r: r and (lambda x: r(put(x))))(p.r)
        p.f = (lambda f: lambda x: f(put(x)))(p.f)
        p.x0, lo, hi = p.x0[free], lo[free], hi[free]
    if np.isfinite(lo).any() or np.isfinite(hi).any():
        p.lo, p.hi, p.x0 = lo, hi, np.clip(p.x0, lo, hi)
    return p


# CUTEst, translated to Python by S2MPJ ----------------------------------------------------------

CLASS = re.compile(r'self\.pbclass\s*=\s*"C-C([A-Z])([A-Z])[A-Z]\d-[A-Z]+-(\w+)-(\w+)"')
SOLUTION = re.compile(r"^#\s*(?:LO|XL|ZL)?\s*SOLTN\s*(\(\s*\d+[^)]*\))?\s+(\S+)", re.MULTILINE)
SQUARES = ("gL2", "gSQ", "gSQR", "gSQUARE")


def number(s):
    try:
        return float(s.upper().replace("D", "E"))
    except ValueError:
        return None


class Dense(np.ndarray):
    """Replaces the sparse matrices of S2MPJ, which are slow for small problems."""

    def __new__(cls, a, **_):
        return (np.zeros(a) if isinstance(a, tuple) else np.array(a, float)).view(cls)

    def toarray(self):
        return np.asarray(self)

    def row(self, key):  # the row of a sparse matrix has two dimensions
        return np.asarray(self)[key[0] : key[0] + 1, key[1]].view(Dense)


class Rows(Dense):
    __getitem__ = Dense.row


def add_s2mpj():
    path = DATA / "S2MPJ"
    for folder in (path, path / "python_problems"):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))
    lib = importlib.import_module("s2mpjlib")
    code = cache(partial(compile, filename="s2mpj", mode="eval"))

    def fast_eval(text):  # the library compiles the same short strings again and again
        frame = sys._getframe(1)
        return eval(code(text), frame.f_globals, frame.f_locals)

    lib.eval = fast_eval
    lib.lil_matrix = Dense


def cutest(squares):
    add_s2mpj()
    path = DATA / "S2MPJ"
    for file in sorted((path / "python_problems").glob("*.py")):
        text = file.read_text(encoding="latin1")
        m = CLASS.search(text)
        if not m or m[2] not in "UB" or (m[1] == "S") != squares or m[1] not in "SOQ":
            continue
        if m[3] != "V" and int(m[3]) > MAX_DIM:
            continue
        p = quiet(lambda x: one_cutest(file.stem, text, None if m[3] == "V" else ()), None)(0)
        if p:
            yield p


def one_cutest(name, text, args):
    """Make a problem. Without args, try some sizes until one works."""
    cls = getattr(importlib.import_module(name), name)
    variable = args is None
    for size in ((10,), (5,), (4,), (3,), (2,), ()) if variable else (args,):
        try:
            b = cls(*size)
        except Exception:  # a size that this problem does not support
            continue
        if b.n <= MAX_DIM or not text:
            break
    else:
        return None
    if hasattr(b, "A"):
        b.A = Rows(b.A.toarray())
    if hasattr(b, "H"):
        b.H = Dense(b.H.toarray())
    equations = not len(getattr(b, "objgrps", ()))
    if equations and not len(getattr(b, "congrps", ())):
        return None  # the translated file has no function
    column = lambda x: np.asarray(x, float).reshape(-1, 1)  # noqa: E731
    nan = lambda x: np.full(b.n, np.nan)  # noqa: E731
    p = Problem(
        cls.__name__ + (f"-{b.n}" if variable else ""),
        "CUTEst",
        quiet(lambda x: float(b.fx(column(x))), np.inf),
        np.array(b.x0, float).ravel(),
        g=quiet(lambda x: np.asarray(b.fgx(column(x))[1], float).ravel(), nan),
        h=quiet(lambda x: np.asarray(b.fgHx(column(x))[2].toarray(), float), lambda x: np.full((b.n, b.n), np.nan)),
    )
    found = SOLUTION.findall(text)
    if not variable and len(found) == 1:
        p.fdoc = number(found[0][1])
    if variable:  # the minimum is given for some sizes only, or is zero for all
        values = {number(v) for _, v in found}
        same = [number(v) for s, v in found if re.search(rf"\b{b.n}\b", s)]
        p.fdoc = same[0] if len(same) == 1 else 0.0 if values == {0.0} else None
    groups = [int(i) for i in (b.congrps if equations else b.objgrps)]
    types = [b.grftype[i] if hasattr(b, "grftype") and i < len(b.grftype) else None for i in groups]
    if equations:  # the residuals of a system of equations, which has no value of its own
        size = len(groups)
        p.r = r = quiet(lambda x: np.asarray(b.cx(column(x)), float).ravel(), lambda x: np.full(size, np.inf))
        p.j = j = quiet(lambda x: b.cJx(column(x))[1].toarray(), lambda x: np.full((size, b.n), np.nan))
        p.f, p.g, p.h = (lambda x: float(np.sum(r(x) ** 2))), (lambda x: 2 * j(x).T @ r(x)), None
    elif groups and all(t in SQUARES for t in types) and not hasattr(b, "H"):
        # f is a sum of weight * u**2 / scale. As a constraint, a group without type gives u / scale
        b.getglobs()
        weight = np.array([float(getattr(b, t)(b, 1, 1.0, i)) for t, i in zip(types, groups)])
        scale = np.ones(len(groups))
        for k, i in enumerate(groups):
            if hasattr(b, "gscale") and i < len(b.gscale) and b.gscale[i] is not None and abs(b.gscale[i]) > 1e-15:
                scale[k] = b.gscale[i]
        factor = np.sqrt(weight * scale)
        original = b.grftype

        def inner(x, nout):
            b.grftype = np.array(["TRIVIAL"] * (max(groups) + 1), dtype=object)
            levels = b.__dict__.pop("conderlvl", None)
            try:
                b.getglobs()
                return b.evalgrsum(False, groups, column(x), nout)
            finally:
                b.grftype = original
                if levels is not None:
                    b.conderlvl = levels

        size = len(groups)
        p.r = quiet(lambda x: inner(x, 1).ravel() * factor, lambda x: np.full(size, np.inf))
        p.j = quiet(lambda x: inner(x, 2)[1].toarray() * factor[:, None], lambda x: np.full((size, b.n), np.nan))
        f0 = p.f(p.x0)
        if not abs(np.sum(p.r(p.x0) ** 2) - f0) <= 1e-9 * abs(f0) + 1e-12 or not (weight * scale > 0).all():
            p.r = p.j = None  # the function of a group is not a square, in spite of its name
    return finish(p, np.array(b.xlower, float).ravel(), np.array(b.xupper, float).ravel())


# More and Wild (2009): 22 functions of MINPACK, 53 problems ---------------------------------------

MW_NAMES = """linear-full linear-rank1 linear-rank1-zero rosenbrock helical powell-singular freudenstein-roth
bard kowalik-osborne meyer watson box3 jennrich-sampson brown-dennis chebyquad brown-almost-linear osborne1
osborne2 bdqrtic cube mancino heart8""".split()

# sum of squares at the start and at the minimum, in the order of dfo.dat (table 2 of arXiv:1710.11005)
MORE_WILD = """72 36  1125 36  1.165420e7 8.380282  1.168591e9 8.380282  4.989195e6 9.880597
5.009356e8 9.880597  24.2 0  1.795769e6 0  2500 0  10600 0  215 0  1.615400e6 0  400.5 48.98425
1.545754e8 48.98425  41.68170 8.214877e-3  1306.234 8.214877e-3  5.313172e-3 3.075056e-4
1.693608e9 87.94586  16.43083 2.287670e-3  2.323367e6 2.287670e-3  26.90417 1.399760e-6
8.158877e6 1.399760e-6  73.67821 4.722381e-10  2.059384e7 4.722381e-10  1031.154 0  4171.306 124.3622
7.926693e6 8.582220e4  3.081064e11 8.582220e4  4.642817e-2 0  3.377064e-2 0  3.861770e-2 3.516874e-3
2.888298e-2 0  3.376327e-2 4.772714e-3  2.674060e-2 2.799762e-3  273.2480 0  16.17411 5.464895e-5
2.093420 4.013774e-2  199.6847 4.013774e-2  904 10.23897  1356 18.28116  1582 22.26059  1808 26.27277
56.5 0  70.5625 0  98.6875 0  2.539084e9 0  6.873795e12 0  3.367961e9 0  3.735127e9 0  3.991072e9 0
1.130015e13 0  9.385672 0  3.365815e10 0""".split()


def jennrich_sampson(x, m):
    t = np.arange(1, m + 1)
    return np.array([-t * np.exp(t * x[0]), -t * np.exp(t * x[1])]).T


def brown_dennis(x, m):
    t = np.arange(1, m + 1) / 5
    a, b = x[0] + t * x[1] - np.exp(t), x[2] + np.sin(t) * x[3] - np.cos(t)
    return 2 * np.array([a, a * t, b, b * np.sin(t)]).T


JACOBIANS = {13: jennrich_sampson, 14: brown_dennis}  # those of BenDFO fail with recent NumPy


def more_wild():
    sys.path.insert(0, str(DATA / "BenDFO" / "py"))
    dfovec = importlib.import_module("dfovec").dfovec
    dfoxs = importlib.import_module("dfoxs").dfoxs
    jacobian = importlib.import_module("jacobian").jacobian
    published = iter(map(float, MORE_WILD))
    for line in (DATA / "BenDFO" / "data" / "dfo.dat").read_text().splitlines():
        if line.strip():
            k, n, m, far = map(int, line.split())
            start, minimum = next(published), next(published)
            yield from_residuals(
                f"{MW_NAMES[k - 1]}-{n}{'-far' if far else ''}",
                "More-Wild",
                partial(lambda x, m, n, k: np.asarray(dfovec(m, n, x, k), float).ravel(), m=m, n=n, k=k),
                partial(JACOBIANS[k], m=m) if k in JACOBIANS else partial(lambda x, m, n, k: jacobian(m, n, x, k)[0], m=m, n=n, k=k),
                np.ravel(dfoxs(n, k, 10.0**far)),
                fstart=start,
                fdoc=minimum,
            )


# Cartis and Roberts (2019): 60 larger problems of CUTEst --------------------------------------------

# file of S2MPJ, arguments, published sum of squares at the start and at the minimum
# (table 3 of arXiv:1710.11005). 8 of the 60 are not in S2MPJ, and some have another name
CARTIS_ROBERTS = {
    "ARGLALE": ((100, 400), 700, 300),
    "ARGLBLE": ((100, 400), 5.460944e14, 99.62547),
    "ARGTRIG": ((100,), 32.99641, 0),
    "ARTIF": ((100,), 36.59115, 0),
    "BRATU2D": ((10,), 0.1560738, 0),
    "BRATU2DT": ((10,), 0.4521311, 1.853474e-5),
    "BRATU3D": ((5,), 4.888529, 0),
    "BROWNAL": ((100,), 2.524757e5, 0),
    "BROYDN3D": ((100,), 111, 0),
    "BROYDNBDLS": ((100,), 2404, 0),
    "CBRATU2D": ((7,), 0.4822531, 0),
    "CHANDHEQ": ((100,), 6.923365, 0),
    "CHEMRCTA": ((50,), 3.0935, 0),
    "CHNROSNB": ((50,), 7635.84, 0),
    "DRCAVTY1": ((10,), 0.4513889, 0),
    "DRCAVTY2": ((10,), 0.4513889, 5.449602e-3),
    "DRCAVTY3": ((10,), 0.4513889, 0),
    "EIGENA": ((10,), 285, 0),
    "EIGENB": ((10,), 19, 0),
    "FLOSP2HH": ((2,), 519, 1 / 3),
    "FLOSP2HL": ((2,), 519, 1 / 3),
    "FLOSP2HM": ((2,), 519, 1 / 3),
    "FLOSP2TH": ((2,), 516, 0),
    "FLOSP2TL": ((2,), 516, 0),
    "FLOSP2TM": ((2,), 516, 0),
    "FREURONE": ((100,), 9.95565e4, 1.196458e4),
    "HATFLDG": ((), 27, 0),
    "HYDCAR20": ((), 1341.663, 0),
    "HYDCAR6": ((), 704.1073, 0),
    "INTEGREQ": ((100,), 0.5730503, 0),
    "METHANB8": ((), 1.043105, 0),
    "METHANL8": ((), 4345.100, 0),
    "MSQRTA": ((10,), 212.7162, 0),
    "MSQRTB": ((10,), 205.0846, 0),
    "OSCIGRNE": ((100,), 6.120720e8, 0),
    "PENLT1NE": ((100,), 1.144806e11, 9.025e-9),
    "PENLT2NE": ((100,), 1.591383e6, 0.9809377),
    "QR3D": ((5,), 1.2, 0),
    "SEMICN2U": ((100, 90), 2.025037e4, 0),
    "SEMICON2": ((100, 90), 2.025037e4, 0),
    "SPMSRTLS": ((34,), 74.33542, 0),
    "VARDIMNE": ((100,), 1.310584e14, 0),
    "WATSONNE": ((31,), 30, 0),
    "YATP1LS": ((10,), 2.073643e6, 0),
    "YATP2LS": ((10,), 1.831687e5, 0),
    "LUKSAN11": ((), 626.0640, 0),
    "LUKSAN12": ((), 3.2160e4, 4292.197),
    "LUKSAN13": ((), 6.4352e4, 2.518886e4),
    "LUKSAN14": ((), 2.6880e4, 123.9235),
    "LUKSAN17": ((), 1.687370e6, 0.4931613),
    "LUKSAN21": ((), 99.98751, 0),
    "LUKSAN22": ((), 2.487686e4, 872.9230),
}


def cartis_roberts():
    add_s2mpj()
    for name, (args, start, minimum) in CARTIS_ROBERTS.items():
        p = one_cutest(name, "", args)
        p.name, p.source, p.fstart, p.fdoc = name, "Cartis-Roberts", start, minimum
        yield p


# Neutron and muon data of FitBenchmarking, with the peak shapes of Mantid ---------------------------


def back_to_back(x, i, a, b, x0, s):
    """Normal distribution convolved with two exponentials, for peaks in time of flight."""
    d, q = x - x0, np.sqrt(2) * abs(s)

    def side(k, d):  # exp(k/2 (k s^2 + 2 d)) erfc((k s^2 + d) / q), without overflow
        u = (k * s * s + d) / q
        return np.where(u > 0, np.exp(-0.5 * (d / s) ** 2) * erfcx(np.maximum(u, 0)), np.exp(np.minimum(k / 2 * (k * s * s + 2 * d), 700)) * erfc(u))

    return i * a * b / (2 * (a + b)) * (side(a, d) + side(b, -d))


SHAPES = {
    "FlatBackground": lambda x, a0: np.full(len(x), a0),
    "LinearBackground": lambda x, a0, a1: a0 + a1 * x,
    "Gaussian": lambda x, h, c, s: h * np.exp(-0.5 * ((x - c) / s) ** 2),
    "ExpDecayOsc": lambda x, a, k, f, phi: a * np.exp(-k * x) * np.cos(2 * np.pi * f * x + phi),
    "BackToBackExponential": back_to_back,
}


def neutron_muon():
    folder = DATA / "fitbenchmarking" / "examples" / "benchmark_problems"
    for file in sorted([*(folder / "Neutron").glob("*.txt"), *(folder / "Muon").glob("*.txt")]):
        text = file.read_text()
        m = re.search(r"^function\s*=\s*'(.*)'", text, re.MULTILINE)
        if not m:
            continue
        parts = [dict(re.findall(r"(\w+)\s*=\s*([^,;\s]+)", s)) for s in m[1].split(";")]
        if any(q["name"] not in SHAPES for q in parts):
            continue
        shapes, x0 = [], []
        for q in parts:
            values = [float(v) for k, v in q.items() if k != "name"]
            shapes.append((SHAPES[q["name"]], len(values)))
            x0 += values
        data = []
        for line in (file.parent / "data_files" / re.search(r"input_file\s*=\s*'(.*)'", text)[1]).read_text().splitlines():
            try:
                data.append([float(v) for v in line.replace(",", " ").split()[:3]])
            except ValueError:
                continue
        x, y, e = np.array([d for d in data if len(d) == 3]).T
        limits = re.search(r"^fit_ranges.*'x'\s*:\s*\[([^,]+),([^\]]+)\]", text, re.MULTILINE)
        use = np.isfinite(y) & (e > 0)
        if limits:
            use &= (x >= float(limits[1])) & (x <= float(limits[2]))
        x, y, e = x[use], y[use], e[use]

        def residuals(p, x=x, y=y, e=e, shapes=shapes):
            total, k = -y, 0
            for shape, n in shapes:
                total = total + shape(x, *p[k : k + n])
                k += n
            return total / e

        yield from_residuals(file.stem, "FitBenchmarking", residuals, None, x0)


LOADERS = {
    "cutest-lsq": partial(cutest, True),
    "cutest-general": partial(cutest, False),
    "more-wild": more_wild,
    "cartis-roberts": cartis_roberts,
    "neutron-muon": neutron_muon,
}


# problems of CUTEst that are also in another collection, or twice in CUTEst
COPIES = set("""BARD BDQRTIC-10 BROWNAL-10 BROWNDEN HELIX JENSMP MEYER3 ROSENBR POWELLSG-4 HYDCAR6LS METHANB8LS METHANL8LS
QR3DLS-40 LEVYMONT7 LEVYMONT-10 BRYBND-10 QUARTC-10 DANWOODLS""".split())


def problems(sets=SETS, only_ok=True):
    """Yield the problems. Copies, and those that verify.py did not confirm, are left out with only_ok."""
    file = HERE / "references.json"
    refs = json.loads(file.read_text()) if file.exists() else {}
    for s in sets:
        for p in LOADERS[s]():
            ref = refs.get(f"{s}/{p.name}", {})
            p.status = "copy" if p.name in COPIES else ref.get("status", "not verified")
            p.fbest, p.xbest = ref.get("fbest", p.fdoc), ref.get("xbest") and np.array(ref["xbest"])
            p.local = ref.get("other minima", [])
            if (s in ("more-wild", "cartis-roberts") or p.name.startswith("LEVYMONT")) and p.fdoc < p.fbest - 1e-4 * max(1, abs(p.fdoc)):
                p.fbest, p.xbest = p.fdoc, None  # published, but not found from this start
            if ref.get("hessian", 0) > 1e-5:
                p.h = None  # wrong in the collection
            if p.status == "ok" or not only_ok:
                yield p
