"""Fit records with an independent reference, for changes of status, covariance quality and HESSE steps.

Runs the 252,000 generated fits of validation-1231 and records MIGRAD, the usual follow-ups, HESSE on every
minimum (also an invalid one) and a second MIGRAD from the final state. Every record is compared with the known
minimum and covariance. Use it from a standalone scratch directory, with validation-1231 in PYTHONPATH.
"""

import concurrent.futures
import runpy
import subprocess as sp
import tempfile
from pathlib import Path

import numpy as np
import precise
from sample_grid import MODES, shards

PROBE = Path(precise.PROBE)


def source():
    probe = runpy.run_path(str(PROBE))
    text = probe["instrument"](probe["PROBE"].read_text())
    marker = '      std::fprintf(stderr, "\\n");'
    assert text.count(marker) == 1 and text.endswith("   }\n}\n")
    text = text.replace(marker, "")
    text = (
        text[:-7]
        + r"""
      if (follow) {
         // Copies: the operations below replace the state inside min.
         const MnUserParameterState parent = min.UserState();
         const double excess = fcn.AboveMinimum(parent.Params());
         std::fprintf(stderr, "|INFO %zu %a %a", min.States().size(), min.Error().Dcovar(), excess);
         auto before = fcn.calls;
         const FunctionMinimum again = MnMigrad(fcn, parent, MnStrategy(strategy))();
         std::fprintf(stderr, "|AGAIN %ld %d %a ", fcn.calls - before, again.IsValid(),
                      fcn.AboveMinimum(again.UserState().Params()));
         PrintState(again.UserState());
         before = fcn.calls;
         MnHesse{}(fcn, min);
         std::fprintf(stderr, "|POST %ld %d %d %d ", fcn.calls - before, min.IsValid(), min.IsAboveMaxEdm(),
                      min.HasReachedCallLimit());
         PrintState(min.UserState());
      }
      std::fprintf(stderr, "\n");
   }
}
"""
    )
    key = "      if (eps > 0"
    assert text.count(key) == 1
    return text.replace(
        key,
        r"""      std::fprintf(stderr, "%d", fcn.kind);
      for (unsigned j = 0; j < n; ++j)
         std::fprintf(stderr, " %a %a %a", double(fcn.a[j]), double(fcn.b[j]), double(fcn.c[j]));
      std::fprintf(stderr, "#");
"""
        + key,
    )


def covariance(kind, a, b):
    """Covariance for Up = 1. Quartic terms and the bend of the valley vanish at the minimum."""
    h = np.diag(2 * np.asarray(a, dtype=float))
    for i, link in enumerate(b[:-1]):
        if kind == 2:
            h[i + 1, i + 1] += 20 * link
        else:
            h[i, i + 1] += link
            h[i + 1, i] += link
    return 2 * np.linalg.inv(h)


def stages(line):
    params, rest = line.rstrip().split(b"#", 1)
    parts = rest.split(b"|")
    return params, {p.split(b" ", 1)[0].decode(): p.split(b" ", 1)[1] for p in parts[1:]}


def problem(params):
    f = params.split()
    a, b, c = np.array([float.fromhex(v.decode()) for v in f[1:]]).reshape(-1, 3).T
    return int(f[0]), a, b, c


def state(text, skip, n):
    """valid, edm, covariance status and errors of a PrintState record"""
    s = text.split()[skip:]
    x = [float.fromhex(v.decode()) for v in s[5 : 5 + 2 * n]]
    return s[0] == b"1", float.fromhex(s[1].decode()), int(s[4]), np.array(x[1::2]), np.array(x[::2])


def pairs(names, fits=12000, jobs=3, follow=None, base="base"):
    """Yield (shard, index, params, base record, {name: record}) for all fits."""
    with tempfile.TemporaryDirectory(dir=".", prefix="followups-") as tmp:
        out = Path(tmp)
        cpp = out / "probe.cxx"
        cpp.write_text(source())
        exes = {n: precise.build(n, cpp, out) for n in (base, *names)}
        with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
            for shard in follow or shards(True):
                files = dict(
                    zip(exes, pool.map(lambda n: precise.run(exes[n], out, shard, fits), exes))
                )
                streams = [files[n].open("rb") for n in exes]
                seen = 0
                for i, lines in enumerate(zip(*streams, strict=True)):
                    seen += 1
                    yield shard, i, lines[0], dict(zip(names, lines[1:]))
                assert seen == fits
                for s, f in zip(streams, files.values()):
                    s.close()
                    f.unlink()
