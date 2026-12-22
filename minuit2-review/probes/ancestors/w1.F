      PROGRAM T
      IMPLICIT DOUBLE PRECISION(A-H,O-Z)
      EXTERNAL F3
      DIMENSION A(5),S(3)
      DATA S/-1D0,-1.001D0,-.95D0/
      CALL MNINIT(5,6,7)
      A(1)=-1
      CALL MNEXCM(F3,'SET PRI',A,1,I,0)
      DO 10 IST=0,1
      DO 10 K=1,3
      CALL MNEXCM(F3,'CLEAR',A,0,I,0)
      A(1)=IST
      CALL SS(IST)
      CALL MNPARM(1,'x',1.1D0,.1D0,0D0,0D0,I)
      CALL MNPARM(2,'y',0.5D0,.1D0,0D0,0D0,I)
      CALL MNEXCM(F3,'MIGRAD',A,0,I,0)
      CALL MNEXCM(F3,'HESSE',A,0,I,0)
      A(1)=1
      A(2)=S(K)
      CALL MNEXCM(F3,'SET PAR',A,2,I,0)
      CALL MNEXCM(F3,'MIGRAD',A,0,I,0)
      PRINT *,'STRATEGY',IST,' START',S(K)
      CALL SH('MIGRAD again')
      CALL MNEXCM(F3,'HESSE',A,0,I,0)
   10 CALL SH('then HESSE')
      END
      SUBROUTINE F3(N,G,F,X,I,FU)
      IMPLICIT DOUBLE PRECISION(A-H,O-Z)
      DIMENSION X(*),G(*)
      F=(X(1)**2-1)**2*EXP(.5D0*X(1))+X(2)**2
      END
      SUBROUTINE SH(L)
#include "minuit/d506dp.inc"
#include "minuit/d506cm.inc"
      CHARACTER L*(*)
      CALL MNSTAT(F,E,ED,NI,NX,IS)
      PRINT '(A20,A,I3,A,I2,A,G10.3,A,G10.3,A,I5,4F9.4)',L,' ISW4=',
     + ISW(4),' ISTAT=',IS,' FMIN=',F,' EDM=',E,' NFCN=',NFCN,
     + U(1),WERR(MAX(1,NIOFEX(1)))*MIN(1,NIOFEX(1)),
     + U(2),WERR(MAX(1,NIOFEX(2)))
      END
      SUBROUTINE SS(I)
#include "minuit/d506dp.inc"
#include "minuit/d506cm.inc"
      ISTRAT=I
      END
