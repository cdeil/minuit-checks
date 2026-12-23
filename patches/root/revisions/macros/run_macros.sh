#!/usr/bin/env bash
# Run the macros of the reviews with the full ROOT build and keep their output: run_macros.sh <name>
set -uo pipefail
name=${1:?name}
here=$HOME/data/root/tasks/revisions/macros
source $HOME/data/root/tasks/internal-gradient/build/bin/thisroot.sh
mkdir -p $here/out-$name
for m in nan_start precision_reset hesse_on_state_at_limit allfixed_fits roofit_cases; do
    (cd $here && root -l -b -q $m.C > out-$name/$m.txt 2>&1; echo "exit $?" >> out-$name/$m.txt)
done
