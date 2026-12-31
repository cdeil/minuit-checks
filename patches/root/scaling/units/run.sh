#!/usr/bin/env bash
set -euo pipefail

here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
builds=${MINUIT_CHECKS_BUILDS:-"$HOME/data/minuit-checks/tasks/night-1231"}
scratch=${MINUIT_CHECKS_SCRATCH:-"$HOME/data/minuit-checks/tasks/units-1231"}
mkdir -p -- "$scratch"
scratch=$(cd -- "$scratch" && pwd)
cd -- "$builds"
for variant in base positive-scalar; do
    "$here/../../validation-1231/probe.sh" "$variant" "$here/units.cxx" "$scratch/units-$variant"
    "$scratch/units-$variant" "$variant" | tee "$scratch/units-$variant.txt"
done
