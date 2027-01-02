"""Write the patches against FitBenchmarking 67bbc42 from a clean copy of its package."""
import difflib, pathlib, sys
src = pathlib.Path(sys.argv[1]); out = pathlib.Path(sys.argv[2])
C = "controllers/minuit_controller.py"
def patch(name, edits):
    text = ""
    files = {}
    for f, old, new in edits:
        t = files.get(f) or (src / f).read_text()
        assert t.count(old) == (2 if "options" in f else 1), (name, f, old, t.count(old))
        files[f] = t.replace(old, new)
    for f, t in files.items():
        o = (src / f).read_text()
        text += "".join(difflib.unified_diff(o.splitlines(1), t.splitlines(1),
            f"a/fitbenchmarking/{f}", f"b/fitbenchmarking/{f}"))
    (out / f"{name}.patch").write_text(text)

STEP = """        self._initial_step = 0.1 * np.array(self.initial_params)
        # set small steps to something sensible(?)
        self._initial_step[self._initial_step < 1e-12] = 1e-12
"""
ABS = (C, STEP, """        self._initial_step = 0.1 * np.abs(self.initial_params)
        self._initial_step[self._initial_step == 0] = 0.1
""")
DEF = [(C, "        self._minuit_problem.errors = self._initial_step\n", "")]
ERR = "        self._minuit_problem.errordef = 1\n"
def err(extra): return (C, ERR, ERR + extra)
TOL = "        self._minuit_problem.tol = 1e-7\n"
MIG = "            self._minuit_problem.migrad()  # run optimizer\n"
NDF = """            ndf = self.cost_func.problem.data_y
            ndf = sum(map(np.size, ndf)) if isinstance(ndf, list) else np.size(ndf)
            ndf = max(ndf - len(self.initial_params), 1)
"""
SCALE = (C, MIG, MIG + NDF + """            m = self._minuit_problem
            m.errordef = max(m.fval / ndf, 1e-300)
            m.migrad()
""")
LOOP = (C, MIG, MIG + NDF + """            m = self._minuit_problem
            for _ in range(5):
                errordef = max(m.fval / ndf, 1e-300)
                if errordef > 0.5 * m.errordef:
                    break
                m.errordef = errordef
                m.migrad()
""")
GRAD = [(C, "    support_for_bounds = True\n", '    jacobian_enabled_solvers = ["migrad"]\n    support_for_bounds = True\n'),
  (C, """            self.cost_func.eval_cost, self.initial_params
        )
""", """            self.cost_func.eval_cost, self.initial_params, grad=grad
        )
"""),
  (C, "        self._minuit_problem = Minuit(\n", """        # only an analytic Jacobian: Migrad makes better numerical derivatives
        grad = None
        if (
            self.minimizer == "migrad"
            and callable(self.problem.jacobian)
            and not self.cost_func.jacobian.use_default_jac
        ):
            grad = self.cost_func.jac_cost
        self._minuit_problem = Minuit(
""")]
patch("steps-abs", [ABS]); patch("steps-default", DEF)
patch("tol", [err(TOL)]); patch("scale", [SCALE]); patch("scale-loop", [LOOP])
patch("grad", GRAD)
patch("abs-tol", [ABS, err(TOL)]); patch("abs-loop", [ABS, LOOP])
patch("best-tol", [ABS, err(TOL)] + GRAD); patch("best-loop", [ABS, LOOP] + GRAD)

def ls(tol):
    return [ABS, ("utils/options.py", '"minuit": ["migrad", "simplex"]', '"minuit": ["migrad-ls", "migrad-ls-grad", "fumili", "fumili-grad"]'), (C, '"all": ["migrad", "simplex"]', '"all": ["migrad-ls", "migrad-ls-grad", "fumili", "fumili-grad"]'),
  (C, "from iminuit import __version__ as iminuit_version\n", "from iminuit import __version__ as iminuit_version\nfrom iminuit.cost import LeastSquares\n"),
  (C, """        self._minuit_problem = Minuit(
            self.cost_func.eval_cost, self.initial_params
        )
""" + ERR, """        # The residual as the model and zero as the data: the same cost for
        # every least-squares cost function of FitBenchmarking.
        grad = None
        if self.minimizer.endswith("-grad"):
            if not callable(self.problem.jacobian):
                raise RuntimeError("no analytic Jacobian")

            def grad(_, *p):
                return np.transpose(self.cost_func.jac_res(p))

        n = len(self.cost_func.eval_r(self.initial_params))
        cost = LeastSquares(
            np.arange(float(n)),
            np.zeros(n),
            np.ones(n),
            lambda _, *p: self.cost_func.eval_r(p),
            grad=grad,
            name=[f"p{i}" for i in range(len(self.initial_params))],
        )
        self._minuit_problem = Minuit(cost, *self.initial_params)
""" + tol),
  (C, 'elif self.minimizer == "migrad":', 'elif self.minimizer.startswith("fumili"):\n            self._minuit_problem.fumili()\n        elif self.minimizer.startswith("migrad"):')]
patch("leastsq", ls("")); patch("leastsq-tol", ls(TOL))

# for section G: what else could MIGRAD and FUMILI do?
patch("strategy2", [ABS, LOOP, err("        self._minuit_problem.strategy = 2\n")])
patch("more-calls", [ABS, (LOOP[0], LOOP[1].replace("migrad()", "migrad()"), LOOP[2].replace("migrad()", "migrad(ncall=20000)"))])
COMBO = [e for e in ls(TOL)]
COMBO[-1] = (C, 'elif self.minimizer == "migrad":', """elif self.minimizer.startswith("fumili"):
            m = self._minuit_problem
            m.fumili()
            if not m.valid:
                # Migrad from the end of Fumili and, if that fails, from the start
                m.migrad()
            if not m.valid:
                end = np.array(m.values), m.fval
                m.reset()
                m.migrad()
                if not m.fval < end[1]:
                    m.values = end[0]
        elif self.minimizer.startswith("migrad"):""")
patch("combo", COMBO)

# not for the controller: count the model calls of all solvers and write one line per fit
F = "core/fitting_benchmarking.py"
patch("count-calls", [
 ("parsing/fitting_problem.py", "        self.function = None\n\n        self._param_names", "        self.function = None\n        self.n_model = self.n_jac = 0\n\n        self._param_names"),
 ("parsing/fitting_problem.py", "        self.timer.check_elapsed_time()\n        x = kwargs", "        self.timer.check_elapsed_time()\n        self.n_model += 1\n        x = kwargs"),
 ("jacobian/analytic_jacobian.py", '        x = kwargs.get("x", self.problem.data_x)\n', '        x = kwargs.get("x", self.problem.data_x)\n        self.problem.n_jac += 1\n'),
 ("parsing/mantid_parser.py", "if seed else None", "if seed else 1"),
 (F, "import os\nimport platform", "import json\nimport os\nimport platform"),
 (F, "                controller.prepare()\n", "                controller.prepare()\n                problem = controller.problem\n                problem.n_model = problem.n_jac = 0\n"),
 (F, "                controller.cleanup()\n                if combine", "                calls = problem.n_model, problem.n_jac\n                controller.cleanup()\n                if combine"),
 (F, "        energy = np.nan\n", "        energy = np.nan\n        calls, message = None, \"\"\n"),
 (F, "        except ValidationException as ex:\n            LOGGER.warning(str(ex))\n", "        except ValidationException as ex:\n            message = str(ex)\n            LOGGER.warning(str(ex))\n"),
 (F, "        except Exception as ex:\n            LOGGER.warning(str(ex))\n", "        except Exception as ex:\n            message = str(ex)\n            LOGGER.warning(str(ex))\n"),
 (F, "            controller.check_bounds_respected()\n\n        return accuracy, runtimes, energy\n", """            controller.check_bounds_respected()

        problem = controller.problem
        if calls is None:
            calls = problem.n_model, problem.n_jac
        with open(os.environ["FITBM_RECORD"], "a") as f:
            record = {
                "problem": problem.name,
                "software": controller.software,
                "minimizer": controller.minimizer,
                "jac": controller.cost_func.jacobian.name(),
                "analytic": callable(problem.jacobian),
                "cost_func": type(controller.cost_func).__name__,
                "start": [float(x) for x in controller.initial_params],
                "params": None
                if controller.final_params is None
                else np.array(
                    controller.final_params, dtype=float
                ).tolist(),
                "ranges": problem.value_ranges,
                "ndata": sum(map(np.size, problem.data_y))
                if problem.multifit
                else int(np.size(problem.data_y)),
                "cost": float(np.sum(accuracy)),
                "runtimes": [float(x) for x in runtimes],
                "flag": controller.flag,
                "func_evals": controller.func_evals,
                "n_model": calls[0],
                "n_jac": calls[1],
                "accurate": getattr(
                    getattr(controller, "_minuit_problem", None),
                    "accurate",
                    None,
                ),
                "message": message[:200],
            }
            f.write(json.dumps(record) + "\\n")

        return accuracy, runtimes, energy
"""),
])

# not for the controller: Mantid gets the parameters as text with 6 significant digits; pass all digits
D = "parsing/mantiddev_parser.py"
patch("mantid-precision", [
 (D, "import mantid.simpleapi as msapi\n", "import re\n\nimport mantid.simpleapi as msapi\n"),
 (D, "from mantid.api import FunctionDomain1DVector\n", "from mantid.api import AlgorithmManager, FunctionDomain1DVector\n"),
 (D, "            return fit_function(x, *all_params_dict.values())\n\n        return wrapped\n", """            return evaluate(x, all_params_dict)

        # str(ifun) and FunctionWrapper.__call__ round the parameters to 6
        # significant digits, so write them into the text with all digits
        members = str(ifun).split(";")
        composite = all(re.match(r"f\\d+\\.", n) for n, _, _ in all_params)

        def text(values):
            out = list(members)
            for key, value in values.items():
                i, name = 0, key
                if composite:
                    i, name = name[1:].split(".", 1)
                    i = int(i)
                out[i], n = re.subn(
                    rf"(?<=,){re.escape(name)}=[^,;()]*",
                    lambda _: f"{name}={float(value)!r}",
                    out[i],
                    count=1,
                )
                if n != 1 and key in params:
                    raise RuntimeError(f"parameter {name} not in {out[i]}")
            return ";".join(out)

        def evaluate(x, values):
            ws = fit_function._execute_algorithm(
                "CreateWorkspace", DataX=x, DataY=x
            )
            alg = AlgorithmManager.createUnmanaged("EvaluateFunction")
            alg.setChild(True)
            alg.initialize()
            alg.setProperty("Function", text(values))
            alg.setProperty("InputWorkspace", ws)
            alg.setProperty("OutputWorkspace", "none")
            alg.execute()
            return np.array(alg.getProperty("OutputWorkspace").value.y(1))

        # all digits must arrive
        test = {
            k: v * (1 + 1e-9) if v else 1.23456789e-9
            for k, v in all_params_dict.items()
        }
        new = msapi.FunctionFactory.createInitialized(text(test))
        free = [i for i in range(ifun.nParams()) if not ifun.isFixed(i)]
        for i in free:
            if new.getParamValue(i) != test[ifun.getParamName(i)]:
                raise RuntimeError(f"digits lost in {ifun.getParamName(i)}")

        return wrapped
"""),
])
