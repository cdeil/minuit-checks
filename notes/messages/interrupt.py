"""Ctrl-C at a random moment of a loop of fits, several child processes at once.
args: runs mode cost   with mode print1..print3 or log-LEVEL (file handler), cost py or c"""
import collections, logging, random, signal, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
if sys.argv[1] == "child":
    mode, cost = sys.argv[2:]
    signal.signal(signal.SIGINT, signal.default_int_handler)
    from iminuit import Minuit
    if cost == "c":
        import numba as nb
        @nb.cfunc(nb.float64(nb.uint32, nb.types.CPointer(nb.float64)), nopython=True)
        def f(n, x): return x[0]**2 + x[1]**2
        m = Minuit(f, (1, 1))
    else:
        m = Minuit(lambda x, y: x**2 + y**2, 1, 1)
    if mode.startswith("print"): m.print_level = int(mode[5:])
    else:
        logging.basicConfig(filename="/dev/null"); logging.getLogger("iminuit").setLevel(mode[4:])
    print("ready", file=sys.stderr, flush=True)
    try:
        while True: m.reset(); m.migrad()
    except KeyboardInterrupt:
        print("caught", file=sys.stderr, flush=True); sys.exit(7)
def one(delay):
    p = subprocess.Popen([sys.executable, __file__, "child", *sys.argv[2:]], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    first = p.stderr.readline(); time.sleep(delay); p.send_signal(signal.SIGINT)
    try: err = p.communicate(timeout=20)[1]
    except subprocess.TimeoutExpired: p.kill(); p.communicate(); return "HANG"
    if p.returncode == 7: return "caught" if err == "caught\n" else "caught, but also printed: " + err[:300]
    return "TERMINATED" if "terminat" in err else f"other {p.returncode} {first}{err[-300:]}"
runs = int(sys.argv[1]); random.seed(1)
with ThreadPoolExecutor(4) as pool: c = collections.Counter(pool.map(one, [random.uniform(0.01, 0.05) for _ in range(runs)]))
print(*sys.argv[2:], dict(c), flush=True)
