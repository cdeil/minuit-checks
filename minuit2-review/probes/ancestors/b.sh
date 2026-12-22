#!/bin/bash
R=~/code/oss/root; M=$R/math/minuit2
I="-Istub  -I$M/inc -I$R/math/mathcore/inc -I$R/core/foundation/inc"
for f in $M/src/*.cxx; do b=$(basename $f .cxx); case $b in *Minuit2Minimizer*|TMinuit2*|TChi2*|TFumili*|TMinuit*) continue;; esac
 echo $f; done | xargs -n1 -P8 bash -c 'c++ -std=c++17 -O1 -w -c '"$I"' "$0" -o "$(basename "$0" .cxx).o" || true' 2> err.txt
grep -m8 error: err.txt
c++ -std=c++17 -w $I p.cxx *.o -o p 2>&1 | head -20; ./p
