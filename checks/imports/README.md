# What does a lazy import save?

[iminuit #1216](https://github.com/scikit-hep/iminuit/pull/1216) adds Python 3.15
[lazy import declarations](https://peps.python.org/pep-0810/) in 15 modules.
Compare the PR with its parent and a variant that changes only the package initializer.
All three use the same compiled extension. Interpreter startup is outside the timer.
Each cell is the median of 21 fresh processes after one warm-up per cell, interleaved
in randomized order. The last two rows start the timer after importing NumPy.

| Operation (ms) | Parent 1b04c53 | Only `__init__.py` | PR 2a26850 |
|---|---:|---:|---:|
| import iminuit | 46.76 | 19.75 | 19.45 |
| Read version | 46.33 | 19.39 | 19.26 |
| Import Minuit | 46.47 | 46.06 | 44.80 |
| Import and run MIGRAD | 46.60 | 46.19 | 45.85 |
| Import Minuit after NumPy | 17.99 | 17.69 | 15.98 |
| Import and run MIGRAD after NumPy | 18.71 | 18.38 | 17.24 |

The bare import and version lookup avoid NumPy. Both load it when the class is
requested. The first-fit interquartile ranges overlap (45.3–49.4 ms vs 43.8–48.2 ms).
The test fit minimizes x² from 1. No fitting throughput claim follows from these timings.

## Public API check

Run each pair in a fresh interpreter. Both yield a callable on the parent and a module
on the PR and initializer-only variant here. The direct import without either first line
works on all three. The first case needs no Qt installation.

```python
import iminuit.minimize
from iminuit import minimize
assert callable(minimize)
```

```python
from PySide6 import QtCore
from iminuit import minimize
assert callable(minimize)
```

## Repeat

Apple silicon, CPython 3.15.3, NumPy 2.5.5, PySide6 Essentials and shiboken6 6.12.1.
Use a full iminuit checkout containing the PR and a ROOT checkout containing its pinned
submodule commit. Run from the checks repository with a C++ compiler, uv and Bash.

```sh
set -eu
im=${IMINUIT_REPO:-$HOME/code/oss/iminuit}
root=${ROOT_REPO:-$HOME/code/oss/root}
cache=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks
mkdir -p "$cache"
d=$(mktemp -d "$cache/imports.XXXXXX")
mkdir -p "$d/base/extern/root" "$d/init/src" "$d/lazy"
git -C "$im" archive 1b04c53e9582be7bc15a240ecab38576e0b891a9 | tar xf - -C "$d/base"
git -C "$im" archive 2a26850e23e90995a5a04bba0dfedc7d921f7c5c src/iminuit | tar xf - -C "$d/lazy"
git -C "$root" archive 56be091a18cc07bc12242d65447d63611b4ebda4 math/minuit2/inc math/minuit2/src math/mathcore/inc math/mathcore/src/Util.cxx core/foundation/inc | tar xf - -C "$d/base/extern/root"
uv venv --python 3.15.3 "$d/venv"
p="$d/venv/bin/python"
uv pip install --python "$p" "$d/base" numpy==2.5.5 PySide6-Essentials==6.12.1
core=$("$p" -c 'import iminuit._core as c; print(c.__file__)')
for v in base lazy; do cp "$core" "$d/$v/src/iminuit/"; done
cp -R "$d/base/src/iminuit" "$d/init/src/"
cp "$d/lazy/src/iminuit/__init__.py" "$d/init/src/iminuit/"
"$p" checks/imports/measure.py "$d"
```
