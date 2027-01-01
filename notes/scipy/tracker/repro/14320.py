# gh-14320: can linprog write the HiGHS log or solution to a file? (unknown options go to HiGHS as they are)
import os, tempfile, warnings, scipy
from scipy.optimize import linprog
print("scipy", scipy.__version__)
warnings.simplefilter("ignore")
with tempfile.TemporaryDirectory() as d:
    for o in ({"log_file": os.path.join(d, "log.txt")}, {"log_file": os.path.join(d, "log2.txt"), "disp": True},
              {"solution_file": os.path.join(d, "sol.txt"), "write_solution_to_file": True}):
        name = os.path.basename(next(iter(o.values())))
        try:
            r = linprog([-1, -2], A_ub=[[1, 1]], b_ub=[1], options=o)
            p = os.path.join(d, name)
            print(list(o), "success", r.success, "| bytes written:", os.path.getsize(p) if os.path.exists(p) else "no file")
        except Exception as e:
            print(list(o), type(e).__name__, str(e)[:100])
