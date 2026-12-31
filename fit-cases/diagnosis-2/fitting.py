"""Public harness. It counts every call of the supplied cost and gradient."""

import json
import sys
import zlib
from dataclasses import dataclass
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np


class Exhausted(RuntimeError):
    """The next call would exceed the budget."""


@dataclass
class Answer:
    conclusion: str  # "minimum", "no_minimum" or "unresolved"
    values: list | None = None
    errors: list | None = None
    interval: tuple | None = None
    evidence: str = ""


class Problem:
    """A cost behind a counter. `cost.bin` is a black box, please leave it closed."""

    def __init__(self, folder):
        folder = Path(folder)
        for name, value in json.loads((folder / "problem.json").read_text()).items():
            setattr(self, name, value)
        self._box = {}
        exec(zlib.decompress((folder / "cost.bin").read_bytes()), self._box)
        self.calls = 0

    @property
    def remaining(self):
        return self.budget - self.calls

    def _spend(self):
        if self.calls >= self.budget:
            raise Exhausted(f"budget of {self.budget} calls spent")
        self.calls += 1

    def cost(self, x):
        self._spend()
        return float(self._box["cost"](np.asarray(x, float)))

    def gradient(self, x):
        self._spend()
        return np.asarray(self._box["gradient"](np.asarray(x, float)))


def load(path):
    spec = spec_from_file_location(Path(path).stem, path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == "__main__":
    np.seterr(all="ignore")
    problem = Problem(sys.argv[1])
    for name in (
        "description",
        "start",
        "limits",
        "errordef",
        "interest",
        "budget",
        "has_gradient",
    ):
        print(f"{name}: {getattr(problem, name)}")
    if len(sys.argv) > 2:
        answer = load(sys.argv[2]).solve(problem)
        fields = {
            k: v if v is None or isinstance(v, str) else np.asarray(v).tolist()
            for k, v in vars(answer).items()
        }
        print(json.dumps(fields | {"calls": problem.calls}, indent=1))
