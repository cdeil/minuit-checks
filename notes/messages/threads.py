"""Fits in several threads with different print levels, also with free-threaded Python."""

import io
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout

from iminuit import Minuit


def run(level):
    n = 0
    for _ in range(300):
        m = Minuit(lambda x, y: (x - level) ** 2 + y**2, 5, 5, name=(f"x{level}", "y"))
        m.print_level = level
        m.migrad()
        n += m.valid
    return n


class Counter(io.StringIO):
    chunks = []

    def write(self, s):
        self.chunks.append(s)
        return len(s)


out = Counter()
with redirect_stdout(out), ThreadPoolExecutor(8) as pool:
    valid = list(pool.map(run, [0, 1, 2, 3, 0, 1, 2, 3]))
text = "".join(out.chunks)
starts = sum(line[:2] in ("E ", "W ", "I ", "D ") for line in text.splitlines())
print("GIL", getattr(sys, "_is_gil_enabled", lambda: True)(), "valid", valid)
levels = {c for c in out.chunks if c in "EWID" and c.strip()}
glued = sum(len(l) > 4 and l[1] in "EWID" and l[0] in "EWID" and l[2] == " " for l in text.splitlines())
print("messages", sum(c in ("E", "W", "I", "D") for c in out.chunks), "lines that start with a level", starts, "glued", glued)
