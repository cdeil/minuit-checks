#!/usr/bin/env bash
# Build the states and the variants from the patches, run the probes and print the tables.
# Needs a ROOT checkout in ~/code/oss/root that has the two commits below, and the GoogleTest archive that
# standalone.sh names.
# Usage: run.sh   (N=12000 fits per configuration; builds and outputs go to TASK_DIR, which should be empty)
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
export TASK_DIR=${TASK_DIR:-$HOME/data/root/tasks/machine-limit}
N=${N:-12000}
before=${BEFORE:-5a86e93171b} # master before ROOT #24707, #24773, #24774, #24775 and #24791
base=${BASE:-11a9e1b9e53}     # master with them
out=$TASK_DIR/out
mkdir -p "$out"

build() { # name ref [patches]
    local w=$TASK_DIR/$1-Release
    PATCH=${3:-} "$here/standalone.sh" "$2" "$1" 'Minuit2.Mi*' 2>/dev/null | tail -1
    for p in machine_limit valley; do
        c++ -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes -I"$w/src/math/minuit2/inc" -I"$w/src/math/mathcore/inc" \
            -I"$w/src/core/foundation/inc" "$here/probes/$p.cxx" "$w"/build/lib/libMinuit2{,Math}.a -pthread -o "$w/$p"
    done
}
build before "$before"
build master "$base"
build accept "$base" "$here/variants/accept.patch"
build continue "$base" "$here/continue.patch"
build minos "$base" "$here/continue.patch $here/minos.patch"
build anycov "$base" "$here/continue.patch $here/variants/minos-any-covariance.patch"
build unbounded "$base" "$here/continue.patch $here/variants/minos-unbounded.patch"
build contours "$base" "$here/continue.patch $here/variants/minos-contours.patch"

slot() { while (($(jobs -rp | wc -l) >= ${JOBS:-12})); do sleep 0.2; done; }
run() { # name build mode precision exponent strategy follow|only
    slot
    "$TASK_DIR/$2-Release/machine_limit" "$4" "$N" "$5" "$3" "$6" "$7" > "$out/$1.$3-$4-o$5-s$6-$7.tsv" &
}
valley() { # name build label precision scale strategy follow|hesse|only
    slot
    "$TASK_DIR/$2-Release/valley" "$4" "$6" "$5" "$7" > "$out/$1.valley-$3-s$6-$7.txt" &
}

# MIGRAD alone
for b in master accept continue; do
    for s in 0 1 2; do
        run $b $b float 1e-7 4 $s only
        run $b $b noise 1e-7 4 $s only
        run $b $b float 1e-10 4 $s only
        for o in 8 10 12; do run $b $b exact 8.88e-16 $o $s only; done
    done
done
for b in master continue; do
    for s in 1 2; do
        valley $b $b 1e-7 1e-7 1 $s only
        valley $b $b default 0 1e4 $s only
    done
done

# MINOS and contours after each valid fit; the exact results come from the same functions without the offset
for s in 0 1 2; do
    for o in 4 8 10 12; do run zero master zero 0 $o $s follow; done
    for b in before master continue minos anycov unbounded contours; do
        for eps in 1e-7 1e-10; do
            run $b $b float $eps 4 $s follow
            run $b $b noise $eps 4 $s follow
        done
        for o in 8 10 12; do run $b $b exact 8.88e-16 $o $s follow; done
        valley $b $b 1e-7 1e-7 1 $s follow
        valley $b $b default 0 1e4 $s follow
    done
    valley master master zero 0 1e-9 $s follow
done
# the same after a fit at strategy 0 that is followed by HESSE
for b in before master continue minos anycov; do
    valley $b $b 1e-7 1e-7 1 0 hesse
    valley $b $b default 0 1e4 0 hesse
done
wait
python3 "$here/tables.py" "$out"
