#!/usr/bin/env bash
# Build the variants, run the probes and print the tables.
# Needs a ROOT checkout in ~/code/oss/root with the local branch keep-precision-after-fit (ROOT #24774),
# and the GoogleTest archive that standalone.sh names.
# Usage: run.sh   (N=12000 fits per configuration, BASE=origin/master, builds and outputs go to TASK_DIR)
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
export TASK_DIR=${TASK_DIR:-$HOME/data/root/tasks/machine-limit}
N=${N:-12000}
base=${BASE:-origin/master}
out=$TASK_DIR/out
mkdir -p "$out"

build() { # name ref [patch]
    local w=$TASK_DIR/$1-Release
    PATCH=${3:-} "$here/standalone.sh" "$2" "$1" 'Minuit2.Migrad*' | tail -1
    for p in machine_limit valley; do
        c++ -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes -I"$w/src/math/minuit2/inc" -I"$w/src/math/mathcore/inc" \
            -I"$w/src/core/foundation/inc" "$here/probes/$p.cxx" "$w"/build/lib/libMinuit2{,Math}.a -pthread -o "$w/$p"
    done
}
build master "$base"
build accept "$base" "$here/variants/accept.patch"
build continue "$base" "$here/continue.patch"
build keep keep-precision-after-fit
build keep-accept keep-precision-after-fit "$here/variants/accept.patch"
build keep-continue keep-precision-after-fit "$here/continue.patch"

run() { # build mode precision exponent strategy follow|only
    "$TASK_DIR/$1-Release/machine_limit" "$3" "$N" "$4" "$2" "$5" "$6" > "$out/$1.$2-$3-o$4-s$5-$6.tsv"
}
for b in master accept continue; do
    for s in 0 1 2; do
        run $b float 1e-7 4 $s only &
        run $b noise 1e-7 4 $s only &
        run $b float 1e-10 4 $s only &
        run $b exact 8.88e-16 8 $s only &
        run $b exact 8.88e-16 10 $s only &
        run $b exact 8.88e-16 12 $s only &
        wait
    done
done
for b in master accept continue keep keep-accept keep-continue; do
    for eps in 1e-7 1e-10; do
        run $b float $eps 4 1 follow &
        run $b noise $eps 4 1 follow &
    done
    wait
done
"$TASK_DIR/master-Release/machine_limit" 0 "$N" 4 exact 1 follow > "$out/reference.tsv"
for b in master continue; do
    for s in 1 2; do
        "$TASK_DIR/$b-Release/valley" 1e-7 $s > "$out/$b.valley-1e-7-s$s.txt" &
        "$TASK_DIR/$b-Release/valley" 0 $s 1e4 > "$out/$b.valley-default-s$s.txt" &
    done
    wait
done
python3 "$here/tables.py" "$out"
