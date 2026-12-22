      PROGRAM T
      IMPLICIT DOUBLE PRECISION(A-H,O-Z)
      EXTERNAL F1,F2,F3
      DIMENSION A(5)
      CALL MNINIT(5,6,7)
      CALL MNPARM(1,'x',0D0,.1D0,0D0,0D0,I)
      CALL MNPARM(2,'y',0D0,.1D0,0D0,0D0,I)
      A(1)=-1
      CALL MNEXCM(F1,'SET PRI',A,1,I,0)
      CALL MNEXCM(F1,'MIGRAD',A,0,I,0)
      CALL MNEXCM(F1,'HESSE',A,0,I,0)
      CALL SH('MIGRAD+HESSE')
      A(1)=1
      CALL MNEXCM(F1,'FIX',A,1,I,0)
      CALL SH('FIX x')
      CALL MNEXCM(F1,'RELEASE',A,1,I,0)
      CALL SH('RELEASE x')
      CALL MNEXCM(F1,'MIGRAD',A,0,I,0)
      CALL MNEXCM(F1,'HESSE',A,0,I,0)
      A(1)=4
      CALL MNEXCM(F1,'SET ERR',A,1,I,0)
      CALL SH('SET ERR 4')
      A(1)=1
      CALL MNEXCM(F1,'SET ERR',A,1,I,0)
      A(1)=1
      A(2)=-10
      A(3)=10
      CALL MNEXCM(F1,'SET LIM',A,3,I,0)
      CALL SH('SET LIM x')
      CALL MNEXCM(F1,'MIGRAD',A,0,I,0)
      CALL MNEXCM(F1,'HESSE',A,0,I,0)
      A(1)=1
      A(2)=5
      CALL MNEXCM(F1,'SET PAR',A,2,I,0)
      CALL SH('SET PAR x 5')
C     MINOS straight after SIMPLEX
      CALL MNEXCM(F1,'CLEAR',A,0,I,0)
      CALL MNPARM(1,'x',0D0,.1D0,0D0,0D0,I)
      CALL MNPARM(2,'y',0D0,.1D0,0D0,0D0,I)
      CALL MNEXCM(F1,'SIMPLEX',A,0,I,0)
      CALL SH('SIMPLEX')
      CALL MNEXCM(F1,'MINOS',A,0,I,0)
      CALL SH('MINOS after SIMPLEX')
      CALL MNERRS(1,EP,EM,EPA,GC)
      PRINT '(A,3F9.4)','   minos x up/lo/parab',EP,EM,EPA
C     call limit then HESSE
      CALL MNEXCM(F2,'CLEAR',A,0,I,0)
      CALL MNPARM(1,'x',-1.2D0,.1D0,0D0,0D0,I)
      CALL MNPARM(2,'y',1D0,.1D0,0D0,0D0,I)
      A(1)=40
      CALL MNEXCM(F2,'MIGRAD',A,1,I,0)
      CALL SH('ROSEN MIGRAD 40')
      CALL MNEXCM(F2,'HESSE',A,0,I,0)
      CALL SH('ROSEN HESSE')
C     two wells
      A(1)=0
      CALL MNEXCM(F3,'SET STR',A,1,I,0)
      CALL MNEXCM(F3,'CLEAR',A,0,I,0)
      CALL MNPARM(1,'x',1.1D0,.1D0,0D0,0D0,I)
      CALL MNPARM(2,'y',0.5D0,.1D0,0D0,0D0,I)
      CALL MNEXCM(F3,'MIGRAD',A,0,I,0)
      CALL MNEXCM(F3,'HESSE',A,0,I,0)
      CALL SH('WELL +1')
      A(1)=1
      A(2)=-1D0
      CALL MNEXCM(F3,'SET PAR',A,2,I,0)
      CALL SH('SET PAR x -1')
      CALL MNEXCM(F3,'MIGRAD',A,0,I,0)
      CALL SH('MIGRAD again')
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
      SUBROUTINE F1(N,G,F,X,I,FU)
      IMPLICIT DOUBLE PRECISION(A-H,O-Z)
      DIMENSION X(*),G(*)
      A=X(1)-1
      B=X(2)-2
      F=A*A+B*B+1.8D0*A*B
      END
      SUBROUTINE F2(N,G,F,X,I,FU)
      IMPLICIT DOUBLE PRECISION(A-H,O-Z)
      DIMENSION X(*),G(*)
      F=(1-X(1))**2+100*(X(2)-X(1)**2)**2
      END
      SUBROUTINE F3(N,G,F,X,I,FU)
      IMPLICIT DOUBLE PRECISION(A-H,O-Z)
      DIMENSION X(*),G(*)
      F=(X(1)**2-1)**2*(1+.5D0*X(1))+X(2)**2
      END
