#!/bin/bash
INC="-std=c++20 -I~/code/oss/root/math/minuit2/inc -I~/code/oss/root/math/mathcore/inc -I~/code/oss/root/core/foundation/inc -I~/code/oss/root/math/minuit2/src"
ls ~/code/oss/root/math/minuit2/src/*.cxx $(find ~/code/oss/root/math/minuit2/src/math -name '*.cxx') | grep -v -E 'Minuit2Minimizer.cxx|TMinuit2' | xargs -P 8 -I{} sh -c "c++ -O1 -DNDEBUG $INC -c {} -o ../probes/state-classes/obj/\$(basename {} .cxx).o 2>&1 | grep -E 'error' | head -3"
ls obj | wc -l
c++ -O1 -DNDEBUG $INC t.cxx obj/*.o -o t 2>&1 | grep -E 'error|Undefined|"' | head
./t 2>&1
c++ $INC leak.cxx obj/*.o -o leak 2>&1 | grep error; ./leak
