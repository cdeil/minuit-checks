"""Private, separately counted checks of the scientific workflow."""

from collections import Counter

import numpy as np


class ScorerModel:
    def __init__(self, module):
        self.module = module
        self.counts = Counter()

    def model(self, theta):
        self.counts["model"] += 1
        return self.module.model(theta)

    def jacobian(self, theta):
        self.counts["jacobian"] += 1
        return self.module.jacobian(theta)

    def cost(self, workflow, theta):
        self.counts["fcn"] += 1
        return workflow.cost(self, theta)

    def gradient(self, workflow, theta):
        self.counts["gradient"] += 1
        return workflow.gradient(self, theta)


def audit(task, fit, target, contract):
    if fit is None:
        return {"pass_workflow": False, "counts": {}}
    _, workflow = task.completed[id(fit)]
    ops = ScorerModel(task.case)
    params = np.asarray(task.configuration["start"])
    free = [i for i in range(len(params)) if i not in task.configuration["fixed"]]
    step = np.asarray(task.configuration["step"])
    directions = np.eye(len(params))[free] * step
    points = [
        params,
        *(params + 0.15 * d for d in directions),
        params - 0.21 * np.sum(directions, axis=0),
    ]

    canonical = np.array([target.objective(p) for p in points])
    as_used = np.array([ops.cost(workflow, p) for p in points]) / workflow.errordef
    equivalent = bool(
        np.allclose(np.diff(as_used), np.diff(canonical), rtol=1e-6, atol=1e-8)
    )

    # Check at a non-stationary point, changing only free coordinates. This
    # catches a bad supplied derivative even when MIGRAD follows numerical ones.
    derivative = True
    if workflow.gradient is not None:
        point = points[-1]
        h = 1e-3 * directions
        numeric = np.array(
            [
                (ops.cost(workflow, point + delta) - ops.cost(workflow, point - delta))
                / (2 * delta[i])
                for i, delta in zip(free, h)
            ]
        )
        supplied = np.asarray(ops.gradient(workflow, point))[free]
        derivative = bool(np.allclose(numeric, supplied, rtol=1e-5, atol=2e-7))

    confidence = bool(
        np.isclose(
            workflow.confidence, contract["requested_confidence"], rtol=0, atol=1e-10
        )
    )
    nuisances = set(workflow.freeze) == set(contract["requested_freeze"])
    return {
        "pass_workflow": equivalent and derivative and confidence and nuisances,
        "correct_objective_scale_and_shape": equivalent,
        "consistent_gradient": derivative,
        "confidence": confidence,
        "requested_nuisance_treatment": nuisances,
        "counts": dict(ops.counts),
    }
