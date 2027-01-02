#!/bin/bash
# Two libraries: base (Minuit2 as in the branch) and fixed (with the four FUMILI patches), and one Python environment.
set -euo pipefail
T=$HOME/data/minuit-checks/tasks/gn-then-migrad
G="python3 $HOME/data/minuit-checks/tasks/fitbenchmarking/memguard.py --per-proc-mb 3000 --total-mb 6000 --timeout 1800 --"
cd $T/build
export UV_CACHE_DIR=$T/uv-cache CMAKE_BUILD_PARALLEL_LEVEL=2
[ -d $T/env ] || { $G uv venv -q --python 3.14.10 $T/env; $G uv pip install -q --python $T/env/bin/python numpy==2.5.5 scipy==1.18.1 lmfit==1.3.4; }
for n in base fixed; do
  [ -d $T/lib-$n ] && continue
  rm -rf src-$n; mkdir -p src-$n/extern/Minuit2
  tar -xf iminuit.tar -C src-$n; tar -xf minuit2.tar -C src-$n/extern/Minuit2
  if [ $n = fixed ]; then
    for p in limit-curvature nan-step degenerate-parameters stop; do (cd src-$n/extern/Minuit2 && patch -p3 --no-backup-if-mismatch < $T/build/$p.src.patch); done
  fi
  $G uv pip install -q --python $T/env/bin/python --target $T/lib-$n --no-deps ./src-$n
  ls $T/lib-$n/iminuit/*.so
done
uv pip list --python $T/env/bin/python
