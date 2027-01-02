#!/bin/bash
# run.sh LIB OUTDIR PROCS PART [ARGS]: one part under the watchdog
set -euo pipefail
T=$HOME/data/minuit-checks/tasks/gn-then-migrad; cd $T/bench; mkdir -p $T/$2
export PYTHONPATH=$T/lib-$1:$T/bench:$T/bench/corpus TESTSETS_DATA=$T/bench/sets PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
lib=$1 out=$2 procs=$3 part=$4; shift 4
python3 $HOME/data/minuit-checks/tasks/fitbenchmarking/memguard.py --per-proc-mb 1500 --total-mb 4000 --timeout ${LIMIT:-1800} --report $T/$out/memory.txt -- \
  $T/env/bin/python gn.py $part $T/$out/$part.jsonl --procs $procs "$@" 2>> $T/$out/$part.log
