#!/bin/bash
# trace.sh PROCS PART [ARGS]: one part under the watchdog, library "fixed" (MIGRAD is the same in "base")
set -euo pipefail
T=$HOME/data/minuit-checks/tasks/gn-then-migrad; cd $T/bench; mkdir -p $T/trace
export PYTHONPATH=$T/lib-fixed:$T/bench:$T/bench/corpus TESTSETS_DATA=$T/bench/sets PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
procs=$1 part=$2; shift 2
python3 $HOME/data/minuit-checks/tasks/fitbenchmarking/memguard.py --per-proc-mb 1500 --total-mb 4000 --timeout ${LIMIT:-1800} --report $T/trace/memory.txt -- \
  $T/env/bin/python trace.py $part $T/trace/$part.jsonl --procs $procs "$@" 2>> $T/trace/$part.log
