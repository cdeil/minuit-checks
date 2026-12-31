"""Public runner for the local fit-diagnosis exercise."""

from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import MappingProxyType

import numpy as np
from iminuit import Minuit


class Exhausted(RuntimeError):
    """The next model or derivative call would exceed the shared budget."""


def load_module(path):
    path = Path(path).resolve()
    spec = spec_from_file_location(path.stem, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Meter:
    def __init__(self, budget):
        self.budget = budget
        self.stage = "checks"
        self.tallies = {}
        self.spent = 0

    @contextmanager
    def phase(self, stage):
        old = self.stage
        self.stage = stage
        try:
            yield
        finally:
            self.stage = old

    def tally(self, kind):
        counts = self.tallies.setdefault(self.stage, Counter())
        if kind in ("model", "jacobian"):
            if self.spent >= self.budget:
                counts["denied"] += 1
                raise Exhausted(f"budget exhausted at {self.spent} invocations")
            self.spent += 1
        counts[kind] += 1


@dataclass(frozen=True)
class Fit:
    values: tuple
    covariance: tuple | None
    objective: float
    valid: bool
    accurate: bool
    at_limit: bool
    reached_call_limit: bool
    forced_covariance: bool
    above_max_edm: bool
    edm: float
    edm_goal: float
    endpoints: tuple | None
    interval_flags: tuple | None
    contour: tuple | None
    region_method: str
    native: tuple
    edits: tuple


@dataclass(frozen=True)
class Workflow:
    cost: object
    gradient: object
    errordef: float
    confidence: float
    freeze: tuple


@dataclass(frozen=True)
class Answer:
    causes: tuple
    evidence: str
    fit: Fit


class Task:
    def __init__(self, case):
        self.case = case
        if not hasattr(case, "SOURCE"):
            case.SOURCE = Path(case.__file__).read_text(encoding="utf-8")
        self.configuration = MappingProxyType(dict(case.CONFIG))
        self.meter = Meter(self.configuration["budget"])
        self.original = None
        self.completed = {}

    @property
    def remaining(self):
        return self.meter.budget - self.meter.spent

    def _kernel_input(self, theta, kind):
        theta = np.asarray(theta, dtype=float)
        if theta.shape != (len(self.configuration["parameters"]),):
            self.meter.tally("invalid_input")
            raise ValueError(f"unexpected model input shape {theta.shape}")
        if not np.all(np.isfinite(theta)):
            self.meter.tally("invalid_input")
            raise ValueError("nonfinite model coordinates")
        for value, (lower, upper) in zip(theta, self.configuration["limits"]):
            if (lower is not None and value < lower) or (upper is not None and value > upper):
                self.meter.tally("outside_domain")
                raise ValueError(f"model coordinate {value} exceeds its limits")
        for index in self.configuration["fixed"]:
            if theta[index] != self.configuration["start"][index]:
                self.meter.tally("changed_constant")
                raise ValueError(f"exact constant at index {index} changed")
        self.meter.tally(kind)
        return theta

    def model(self, theta):
        return self.case.model(self._kernel_input(theta, "model"))

    def jacobian(self, theta):
        return self.case.jacobian(self._kernel_input(theta, "jacobian"))

    def cost(self, theta, callback=None):
        self.meter.tally("fcn")
        callback = self.case.cost if callback is None else callback
        return float(callback(self, np.asarray(theta)))

    def gradient(self, theta, callback=True):
        callback = self.case.gradient if callback is True else callback
        if not callable(callback):
            raise ValueError("the supplied workflow has no analytic gradient")
        self.meter.tally("gradient")
        return np.asarray(callback(self, np.asarray(theta)))

    def reproduce(self):
        """Replay the supplied fit and uncertainty calculation exactly once."""
        if self.original is None:
            self.original = self.run(reproduce=True)
        return self.original

    def run(
        self,
        *,
        cost=None,
        gradient=True,
        errordef=None,
        confidence=None,
        freeze=None,
        tol=None,
        hesse=False,
        start=None,
        reproduce=False,
        compute_region=None,
    ):
        """Run MIGRAD and compute the requested interval or joint contour."""
        config = self.configuration
        edits = []
        if cost is not None and cost is not self.case.cost:
            edits.append("cost")
        has_gradient = self.case.gradient is not None
        if gradient is not True and gradient is not self.case.gradient:
            if gradient is not False or has_gradient:
                edits.append("gradient")
        if errordef is not None and errordef != config["errordef"]:
            edits.append("errordef")
        if confidence is not None and confidence != config["reported_confidence"]:
            edits.append("confidence")
        if freeze is not None and tuple(freeze) != config["freeze"]:
            edits.append("interval_freeze")

        errordef = config["errordef"] if errordef is None else errordef
        confidence = config["reported_confidence"] if confidence is None else confidence
        freeze = config["freeze"] if freeze is None else tuple(freeze)
        start = config["start"] if start is None else tuple(start)
        supplied = has_gradient if gradient is True else bool(gradient)
        m = Minuit(
            lambda *theta: self.cost(theta, cost),
            *start,
            name=config["parameters"],
            grad=(lambda *theta: self.gradient(theta, gradient)) if supplied else None,
        )
        m.errordef = errordef
        m.errors[:] = config["step"]
        m.limits[:] = config["limits"]
        for index in config["fixed"]:
            m.fixed[index] = True
        m.tol = config["tol"] if tol is None else tol

        stage = "reproduce_fit" if reproduce else "fit"
        with self.meter.phase(stage):
            m.migrad(ncall=self.remaining, iterate=1, use_simplex=False)
            if hesse and m.valid:
                m.hesse(ncall=self.remaining)

        valid = bool(m.valid)
        accurate = bool(m.accurate)
        at_limit = bool(m.fmin.has_parameters_at_limit)
        reached_call_limit = bool(m.fmin.has_reached_call_limit)
        forced_covariance = bool(m.fmin.has_made_posdef_covar)
        above_max_edm = bool(m.fmin.is_above_max_edm)
        edm = float(m.fmin.edm)
        edm_goal = float(m.fmin.edm_goal)
        values = tuple(m.values)
        covariance = None if m.covariance is None else tuple(map(tuple, m.covariance))
        objective = float(m.fval)
        endpoints = None
        flags = None
        contour = None
        region_method = "native" if compute_region is None else "computed"

        stage = "reproduce_uncertainty" if reproduce else "uncertainty"
        with self.meter.phase(stage):
            if valid and config["interest"]:
                if compute_region is not None:
                    region = compute_region(self, values, covariance, confidence, freeze)
                    if len(config["interest"]) == 1:
                        endpoints = tuple(region)
                    else:
                        contour = tuple(map(tuple, region))
                elif self.remaining > 0:
                    for name in freeze:
                        m.fixed[name] = True
                    if freeze:
                        m.migrad(ncall=self.remaining, iterate=1, use_simplex=False)
                    if m.valid and len(config["interest"]) == 1:
                        (name,) = config["interest"]
                        m.minos(name, cl=confidence, ncall=self.remaining)
                        error = m.merrors[name]
                        endpoints = (m.values[name] + error.lower, m.values[name] + error.upper)
                        flags = (error.lower_valid, error.upper_valid, error.at_lower_limit,
                                 error.at_upper_limit, error.lower_new_min, error.upper_new_min)
                    elif m.valid:
                        contour = tuple(map(tuple, m.mncontour(*config["interest"], cl=confidence,
                                                               size=config["vertices"])))

        result = Fit(values=values, covariance=covariance, objective=objective, valid=valid,
                     accurate=accurate, at_limit=at_limit, reached_call_limit=reached_call_limit,
                     forced_covariance=forced_covariance, above_max_edm=above_max_edm,
                     edm=edm, edm_goal=edm_goal, endpoints=endpoints, interval_flags=flags,
                     contour=contour, region_method=region_method, native=(m.nfcn, m.ngrad),
                     edits=tuple(edits))
        workflow = Workflow(self.case.cost if cost is None else cost,
                            self.case.gradient if gradient is True else gradient or None,
                            errordef, confidence, freeze)
        self.completed[id(result)] = (result, workflow)
        return result


if __name__ == "__main__":
    from dataclasses import asdict
    import json
    from sys import argv

    if len(argv) not in (2, 3):
        raise SystemExit("usage: python challenge.py CASE.py [CANDIDATE.py]")
    task = Task(load_module(argv[1]))
    print(task.case.DESCRIPTION)
    result = task.reproduce()
    answer = Answer((), "Submitted workflow.", result)
    if len(argv) == 3:
        answer = load_module(argv[2]).solve(task)
    print(json.dumps({"answer": asdict(answer), "counts": task.meter.tallies}, indent=2))
