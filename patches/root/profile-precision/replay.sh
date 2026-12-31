#!/usr/bin/env bash
# Use build.sh once, then compare independently installed bindings, grouped by seed.
set -euo pipefail
dir=${1:?Usage: replay.sh BUILD_DIR VARIANT...}
shift
(( $# > 0 )) || { echo 'Specify at least one variant' >&2; exit 2; }
q=$(cd "$(dirname "$0")" && pwd)
dir=$(cd "$dir" && pwd)
py=$dir/env/bin/python
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
for name in "$@"; do
    [[ $name =~ ^[a-z0-9][a-z0-9-]*$ && -f $dir/$name/iminuit/__init__.py ]] || exit 2
    export PYTHONPATH=$dir/$name
    "$py" -B -c 'import iminuit,os,pathlib; assert pathlib.Path(iminuit.__file__).resolve().parent.parent == pathlib.Path(os.environ["PYTHONPATH"])'
    for first in 0 100 1000; do
        case $first in
            0) count=100 ;;
            100) count=900 ;;
            1000) count=1000 ;;
        esac
        echo "$name seeds $first..$((first+count-1))"
        prefix=$dir/$name-$first
        "$py" -B "$q/likelihoods.py" --first "$first" --count "$count" --save "$prefix.json" > "$prefix.log" 2>&1 || {
            tail -15 "$prefix.log" >&2
            exit 1
        }
        grep -E '^(gauss|poisson|expdecay) ' "$prefix.log"
        if [[ ${QUICK:-0} == 1 ]]; then break; fi
    done
done
