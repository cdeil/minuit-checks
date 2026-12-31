"""Ctrl-C at a random moment of a loop of fits that print."""
import os, signal, subprocess, sys, time, random
if len(sys.argv) > 1:
    from iminuit import Minuit
    m = Minuit(lambda x, y: x**2 + y**2, 1, 1)
    m.print_level = int(sys.argv[1])
    print("ready", file=sys.stderr, flush=True)
    while True:
        m.reset().migrad()
random.seed(1)
codes = {}
for i in range(60):
    p = subprocess.Popen([sys.executable, __file__, "2"], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    p.stderr.readline()
    time.sleep(random.uniform(0.01, 0.05))
    p.send_signal(signal.SIGINT)
    err = p.communicate()[1]
    k = (p.returncode, "terminating" in err)
    codes[k] = codes.get(k, 0) + 1
print("(return code, std::terminate): number of runs", codes)
