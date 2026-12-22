R=~/code/oss/root; I="-Istub -I$R/math/minuit2/inc -I$R/math/mathcore/inc -I$R/core/foundation/inc"
c++ -std=c++17 -w -c $I $R/math/mathcore/src/Util.cxx -o Util.o 2>&1 | grep error
c++ -std=c++17 -w $I p.cxx *.o -o p 2>&1 | head -5; ./p
