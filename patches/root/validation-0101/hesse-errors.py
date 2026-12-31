"""Compare the errors of HESSE after MIGRAD with the covariance at the known minimum.

Runs the largest offset setting and the offset-free control, on the reference, on the reference with an
explicit limit of 100,000 calls, and on the named builds. Prints fit 7973, the only one that changes with the
separate HESSE budget on macOS. Run like records.py.
"""

import sys
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
import precise
import profile_levels

from records import covariance, errors

names = sys.argv[1:]
with tempfile.TemporaryDirectory(dir=".", prefix="post-") as tmp:
    out = Path(tmp)
    code = profile_levels.instrument(None)
    (out / "probe.cxx").write_text(code)
    # The same operation on the reference with an explicit, large limit
    assert code.count("MnHesse{}(fcn, min);") == 1
    (out / "large.cxx").write_text(
        code.replace("MnHesse{}(fcn, min);", "MnHesse{}(fcn, min, 100000);")
    )
    runs = [("base", "probe"), ("base", "large")] + [(n, "probe") for n in names]
    exes = {}
    for n, c in runs:
        (out / c).mkdir(exist_ok=True)
        exes[n, c] = precise.build(n, out / f"{c}.cxx", out / c)
    for shard in [(("exact", "8.88e-16", 10), s) for s in range(3)] + [
        (("zero", "0", 4), s) for s in range(3)
    ]:
        for key, exe in exes.items():
            path = precise.run(exe, out / key[1], shard, 12000)
            c = Counter()
            for i, line in enumerate(path.open("rb")):
                p, r = line.split(b"#", 1)
                f = p.split()
                stages, ok = precise.parse(r, i)
                if not ok:
                    continue
                a, b, _ = (
                    np.array([float.fromhex(v.decode()) for v in f[1:]])
                    .reshape(-1, 3)
                    .T
                )
                true = np.sqrt(np.diag(covariance(int(f[0]), a, b)))
                state = b" ".join(stages["POST"].split()[5:])
                mig = b" ".join(stages["MIGRAD"].split()[5:])
                _, status, err = errors(state, len(a))
                valid = stages["POST"].split()[2] == b"1"
                ratio = err / true
                if shard == (("exact", "8.88e-16", 10), 1) and i == 7973:
                    print(
                        key,
                        i,
                        "minimum valid",
                        valid,
                        "covariance",
                        status,
                        np.round(ratio, 4).tolist(),
                        "MIGRAD",
                        errors(mig, len(a))[1],
                        np.round(errors(mig, len(a))[2] / true, 4).tolist(),
                        stages["POST"].split()[1],
                    )
                if status == 3 and valid:
                    c["accurate"] += 1
                    c["off by 10%"] += np.any(np.abs(ratio - 1) > 0.1)
                    c["off by factor 2"] += np.any((ratio > 2) | (ratio < 0.5))
            path.unlink()
            print(shard, key, dict(c), flush=True)
