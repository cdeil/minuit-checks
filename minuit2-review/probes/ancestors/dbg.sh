sed "s/      CALL MNEXCM(F3,'SET STR',A,1,I,0)/      CALL SS(IST)/" w.F > w1.F
cat >> w1.F <<'F'
      SUBROUTINE SS(I)
#include "minuit/d506dp.inc"
#include "minuit/d506cm.inc"
      ISTRAT=I
      END
F
gfortran -std=legacy -w -I../f77 -c w1.F -o s0/w1.o && gfortran s0/w1.o $(ls *.o | grep -v '^t.o') -o s0/w1 && ./s0/w1 | grep -A1 "STRATEGY\|again"
