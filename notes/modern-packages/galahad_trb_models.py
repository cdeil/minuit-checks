"""galahad_trb_models.py MODEL free|bounds [NORM]: the example of GALAHAD's own test for trb, with another model. Prints the status."""
import sys
import numpy as np
from galahad import trb

model, bounds = int(sys.argv[1]), sys.argv[2] == "bounds"
options = trb.initialize()
options["print_level"] = 0
options["model"] = model
options["alive_unit"] = -1
if len(sys.argv) > 3:
    options["norm"] = int(sys.argv[3])
if model != 2:
    options["hessian_available"] = False
p, n = 4, 3
x_l = np.array([-np.inf, -np.inf, 0.0]) if bounds else np.full(3, -np.inf)
x_u = np.array([1.1, 1.1, 1.1]) if bounds else np.full(3, np.inf)
H_row, H_col = np.array([0, 2, 1, 2, 2]), np.array([0, 0, 1, 1, 2])
trb.load(n, "coordinate", 5, H_row, H_col, None, options=options)
eval_f = lambda x: (x[0] + x[2] + p) ** 2 + (x[1] + x[2]) ** 2 + np.cos(x[0])
eval_g = lambda x: np.array([2 * (x[0] + x[2] + p) - np.sin(x[0]), 2 * (x[1] + x[2]), 2 * (x[0] + x[2] + p) + 2 * (x[1] + x[2])])
eval_h = lambda x: np.array([2 - np.cos(x[0]), 2.0, 2.0, 2.0, 4.0])
x, g = trb.solve(n, 5, x_l, x_u, np.array([1.0, 1.0, 1.0]), eval_f, eval_g, eval_h)
inform = trb.information()
print("model", model, "bounds", bounds, "status", inform["status"], "f", round(inform["obj"], 6), "x", np.round(x, 4), "iter", inform["iter"])
trb.terminate()
