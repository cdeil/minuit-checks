R=~/code/oss/root/math/mathcore
export F="-std=c++17 -g -O1 -fsanitize=address,undefined -Iinc -DMATHCORE_STANDALONE -DROOT_Math_VecTypes -DMATH_NO_PLUGIN_MANAGER"
mkdir -p obj
cat > one.sh <<'X'
c++ $F -c $1 -o obj/$(basename $1 .cxx).o
X
(ls src/*.cxx | grep -v -e TMinuit2 -e NumericalDerivator; for b in GenAlgoOptions IOptions Minimizer MinimizerOptions ParameterSettings Util; do echo $R/src/$b.cxx; done) | xargs -P 10 -n 1 sh one.sh
