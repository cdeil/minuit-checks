"""Fit both published starts of every NIST model through shared Python callbacks."""

import argparse
import ctypes as ct
import json
import os
import platform
import sys
import warnings
from pathlib import Path

import iminuit
import numpy as np
import scipy
from jacobian import nist_jacobian
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "fit-cases"))
import nist
from cases import nist_cases

METHODS = (
    "rust",
    "fumili",
    "migrad-numeric",
    "migrad-analytic",
    "trf-numeric",
    "trf-analytic",
)
LIMIT = 10_000
MINUIT_TOL = 1e-5
TRF_TOL = 1e-10
DATA = Path(os.environ.get("MINUIT_CHECKS_DATA", Path.home() / "data/minuit-checks"))
WORK = DATA / "tasks/residuals-1231"


class Calls:
    def __init__(self, residual, jacobian):
        self.raw_residual = residual
        self.raw_jacobian = jacobian
        self.nres = self.njac = self.nonfinite_residual = self.nonfinite_jacobian = 0

    def residual(self, p):
        self.nres += 1
        r = self.raw_residual(p)
        self.nonfinite_residual += int(not np.isfinite(r).all())
        return r

    def jacobian(self, p):
        self.njac += 1
        j = self.raw_jacobian(p)
        self.nonfinite_jacobian += int(not np.isfinite(j).all())
        return j

    def cost(self, *p):
        r = self.residual(p)
        return float(r @ r)

    def gradient(self, *p):
        return 2 * self.jacobian(p).T @ self.residual(p)

    def stats(self):
        return {
            "residual_calls": self.nres,
            "jacobian_calls": self.njac,
            "nonfinite_residual_calls": self.nonfinite_residual,
            "nonfinite_jacobian_calls": self.nonfinite_jacobian,
        }


DOUBLE_PTR = ct.POINTER(ct.c_double)
EVALUATE = ct.CFUNCTYPE(None, DOUBLE_PTR, DOUBLE_PTR)


class NativeFit(ct.Structure):
    _fields_ = [
        ("x", DOUBLE_PTR),
        ("errors", DOUBLE_PTR),
        ("fval", ct.c_double),
        ("nfcn", ct.c_size_t),
        ("valid", ct.c_int),
        ("call_limit", ct.c_int),
        ("unproven", ct.c_int),
        ("covariance", ct.c_int),
    ]


class NativeProfile(ct.Structure):
    _fields_ = [
        ("parameter", ct.c_size_t),
        ("up", ct.c_double),
        ("residual", EVALUATE),
        ("lower", ct.c_double),
        ("upper", ct.c_double),
        ("lower_valid", ct.c_int),
        ("upper_valid", ct.c_int),
        ("nfcn", ct.c_size_t),
    ]


def ptr(array):
    return array.ctypes.data_as(DOUBLE_PTR)


def native_solver(method, directory):
    suffix = "dylib" if sys.platform == "darwin" else "so"
    libs = {
        "rust": f"rust-target/release/libresiduals_rust.{suffix}",
        "fumili": f"root-bridge/libresiduals_fumili.{suffix}",
    }
    solver = getattr(ct.CDLL(str(directory / libs[method])), f"run_{method}")
    solver.argtypes = [
        ct.c_size_t,
        ct.c_size_t,
        DOUBLE_PTR,
        DOUBLE_PTR,
        ct.c_size_t,
        ct.c_double,
        EVALUATE,
        *([EVALUATE] if method == "fumili" else []),
        ct.POINTER(NativeFit),
        ct.POINTER(NativeProfile),
    ]
    solver.restype = ct.c_int

    def solve(case, nobs, calls, profile=None):
        start, step = np.asarray(case.start), np.asarray(case.step)
        npar = len(start)
        x, errors = np.empty(npar), np.empty(npar)
        fit = NativeFit(ptr(x), ptr(errors))
        caught = []

        def callback(fun, shape):
            @EVALUATE
            def wrapped(p, output):
                p = np.ctypeslib.as_array(p, shape=(npar,))
                out = np.ctypeslib.as_array(output, shape=shape)
                try:
                    out[:] = fun(p)
                except Exception as exc:  # noqa: BLE001 - re-raise after returning through ctypes
                    if not caught:
                        caught.append(exc)
                    out.fill(np.nan)

            return wrapped

        callbacks = [callback(calls.residual, (nobs,))]
        if method == "fumili":
            callbacks.append(callback(calls.jacobian, (nobs, npar)))
        target = None
        if profile is not None:
            profile_calls = Calls(calls.raw_residual, calls.raw_jacobian)
            parameter, up = profile
            target = NativeProfile(
                parameter, up, callback(profile_calls.residual, (nobs,))
            )
        status = solver(
            npar,
            nobs,
            ptr(start),
            ptr(step),
            LIMIT,
            MINUIT_TOL,
            *callbacks,
            ct.byref(fit),
            ct.byref(target) if target is not None else None,
        )
        if caught:
            raise caught[0]
        if status:
            return {
                "x": start,
                "valid": False,
                "reported_cost": None,
                "status": status,
                "call_limit": False,
                "covariance": None,
                "native_errors": None,
            }
        result = {
            "x": x,
            "valid": bool(fit.valid),
            "reported_cost": fit.fval,
            "status": status,
            "nfev": fit.nfcn,
            "call_limit": bool(fit.call_limit),
            "unproven": bool(fit.unproven),
            "covariance": fit.covariance,
            "native_errors": errors if fit.covariance > 0 else None,
        }
        if target is not None and fit.valid:
            result["profile"] = dict(
                offsets=[target.lower, target.upper],
                valid=[bool(target.lower_valid), bool(target.upper_valid)],
                reported_calls=target.nfcn,
                **profile_calls.stats(),
            )
        return result

    return solve


def migrad(case, calls, analytic, profile=None):
    fit = iminuit.Minuit(
        calls.cost, *case.start, grad=calls.gradient if analytic else None
    )
    fit.errordef = 1.0
    fit.errors = case.step
    fit.tol = MINUIT_TOL
    fit.migrad(ncall=LIMIT, iterate=1, use_simplex=False)
    m = fit.fmin
    result = {
        "x": np.array(fit.values),
        "valid": fit.valid,
        "reported_cost": fit.fval,
        "nfev": fit.nfcn,
        "njev": fit.ngrad,
        "call_limit": m.has_reached_call_limit,
        "above_max_edm": m.is_above_max_edm,
        "native_errors": np.array(fit.errors) if m.has_covariance else None,
        "accurate_covariance": m.has_accurate_covar,
        "made_posdef_covariance": m.has_made_posdef_covar,
    }
    if profile is not None and fit.valid:
        parameter, up = profile
        previous = calls.stats()
        fit.errordef = up
        fit.tol = 0.1
        fit.minos(parameter, ncall=LIMIT)
        errors = fit.merrors[fit.parameters[parameter]]
        result["profile"] = dict(
            offsets=[errors.lower, errors.upper],
            valid=[errors.lower_valid, errors.upper_valid],
            reported_calls=errors.nfcn,
            **{name: value - previous[name] for name, value in calls.stats().items()},
        )
    return result


def trf(case, calls, analytic):
    fit = least_squares(
        calls.residual,
        case.start,
        jac=calls.jacobian if analytic else "2-point",
        method="trf",
        x_scale=1.0,
        loss="linear",
        max_nfev=LIMIT,
        ftol=TRF_TOL,
        xtol=TRF_TOL,
        gtol=TRF_TOL,
    )
    return {
        "x": fit.x,
        "valid": fit.success,
        "reported_cost": 2 * fit.cost,
        "status": fit.status,
        "nfev": fit.nfev,
        "njev": fit.njev,
        "call_limit": fit.status == 0,
        "native_errors": None,
    }


def gn_errors(jac, variance):
    """OLS standard errors from a column-scaled SVD, when full rank."""
    scale = np.linalg.norm(jac, axis=0)
    if not np.all(np.isfinite(scale) & (scale > 0)):
        return None
    _, singular, vt = np.linalg.svd(jac / scale, full_matrices=False)
    if singular[-1] <= singular[0] * np.finfo(float).eps * max(jac.shape):
        return None
    return np.linalg.norm(vt.T / singular, axis=1) * np.sqrt(variance) / scale


def assess(case, entry, result, jacobian):
    # Reuse the fitting corpus's target and check a fresh residual evaluation.
    x = result["x"]
    if not case.inside(x):
        return {"reached": False, "score": None}
    score = case.f(x)
    target_error = abs(score - case.target) / case.target
    answer_error = np.max(np.abs(x - entry["solution"]) / entry["sd"])
    reached = case.reached(x, score)
    output = {
        "reached": bool(reached),
        "score": score,
        "relative_rss_error": target_error,
        "max_parameter_error_in_nist_sd": answer_error,
    }
    if reached:
        variance = score / (len(entry["rows"]) - len(x))
        independent = gn_errors(jacobian(x), variance)
        if independent is not None:
            output["gn_sd"] = independent
        if result["native_errors"] is not None:
            output["native_sd"] = result["native_errors"] * np.sqrt(variance)
    return output


def clean(value):
    if isinstance(value, dict):
        return {key: clean(item) for key, item in value.items()}
    if isinstance(value, np.ndarray):
        return [clean(item) for item in value.tolist()]
    if isinstance(value, np.generic):
        return clean(value.item())
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value


def compare(directory, selected, methods):
    entries = json.loads(nist.FIXTURE.read_text())
    native = {
        method: native_solver(method, directory)
        for method in ("rust", "fumili")
        if method in methods
    }
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", iminuit.warnings.IMinuitWarning)
        for case in nist_cases():
            name = case.name.split("/")[1]
            if selected and name not in selected:
                continue
            entry = entries[name]
            jacobian = nist_jacobian(name, entry)
            for method in methods:
                calls = Calls(case.residual, jacobian)
                if method in native:
                    result = native[method](case, len(entry["rows"]), calls)
                elif method.startswith("migrad"):
                    result = migrad(case, calls, method.endswith("-analytic"))
                else:
                    result = trf(case, calls, method.endswith("-analytic"))
                objective = assess(case, entry, result, jacobian)
                yield clean(
                    dict(
                        case=case.name,
                        method=method,
                        **calls.stats(),
                        **result,
                        **objective,
                    )
                )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-dir", type=Path, default=WORK)
    parser.add_argument("--case", nargs="+", choices=nist.NAMES)
    parser.add_argument("--method", nargs="+", choices=METHODS, default=METHODS)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    provenance = {
        "python": platform.python_version(),
        "machine": platform.machine(),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "iminuit": iminuit.__version__,
        "native_limit": LIMIT,
        "minuit_tol": MINUIT_TOL,
        "trf_tol": TRF_TOL,
    }
    with args.output.open("w") as out:
        print(json.dumps({"environment": provenance}), file=out)
        for row in compare(args.native_dir, args.case, args.method):
            print(json.dumps(row, allow_nan=False, sort_keys=True), file=out)


if __name__ == "__main__":
    main()
