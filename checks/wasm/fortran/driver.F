C     SPDX-License-Identifier: GPL-2.0-or-later
#include "minuit/pilot.h"
      subroutine runfit(method,x0,y0,upper,res)
#include "minuit/d506dp.inc"
#include "minuit/d506cm.inc"
      double precision res(15),cov(2,2)
      external objective,unused,bounded
      double precision target
      common /problem/ target

      call mninit(5,6,7)
      isw(5)=-1
      if (method.eq.0) then
         npar=1
         nexofi(1)=1
         nvarl(1)=4
         alim(1)=y0
         blim(1)=upper
         u(1)=x0
         call mnexin(x)
         call mninex(x)
         res(1)=u(1)
         return
      endif

      if (method.eq.5) then
         target=y0
         call mnparm(1,'x',x0,0.1d0,0.d0,upper,ierr)
         isw(3)=1
         nfcnmx=200+100*npar+5*npar**2
         epsi=0.1*up
         apsi=epsi
         isw(1)=0
         call mnmigr(bounded,unused)
         res(1)=u(1)
         res(3)=amin
         res(4)=isw(4)
         res(15)=0
         return
      endif

      call mnparm(1,'x',x0,0.1d0,0.d0,0.d0,ierr)
      call mnparm(2,'y',y0,0.1d0,0.d0,0.d0,ierr)
C     Same defaults as the command dispatcher MNEXCM.
      nfcnmx=200+100*npar+5*npar**2
      epsi=0.1*up
      isw(1)=0
      if (method.eq.2) then
         call mnsimp(objective,unused)
      else
         apsi=epsi
         call mnmigr(objective,unused)
         call mnwerr
      endif
C     HESSE and MINOS show only calls after the initial MIGRAD fit.
      res(15)=0
      if (method.ge.3) res(15)=nfcn
      if (isw(4).eq.1 .and. method.eq.3) then
         call mnhess(objective,unused)
         call mnwerr
      endif
      if (isw(4).eq.1 .and. method.eq.4) then
         word7(2)=0.d0
         epsi=0.1*up
         call mncuve(objective,unused)
         call mnmnos(objective,unused)
         call mnerrs(1,res(12),res(11),err,gcc)
         call mnerrs(2,res(14),res(13),err,gcc)
      endif
      res(1)=u(1)
      res(2)=u(2)
      res(3)=amin
      res(4)=isw(4)
      res(5)=werr(1)
      res(6)=werr(2)
      res(7)=isw(2)
      if (isw(2).gt.0) then
         call mnemat(cov,2)
         res(8)=cov(1,1)
         res(9)=cov(1,2)
         res(10)=cov(2,2)
      endif
      end

      subroutine objective(n,g,f,p,flag,futil)
      integer n,flag
      double precision g(*),p(*),f,x,y
      external futil
      x=p(1)
      y=p(2)
      f=x*x+((y-0.45d0*x-0.18d0*x*x)/0.55d0)**2
      call record(x,y,f)
      end

      subroutine bounded(n,g,f,p,flag,futil)
      integer n,flag
      double precision g(*),p(*),f,target
      common /problem/ target
      external futil
      f=(p(1)-target)**2
      if (flag.eq.2) g(1)=2.d0*(p(1)-target)
      call record(p(1),target,f)
      end

      subroutine unused
      end

      logical function intrac(dummy)
      double precision dummy
      intrac=.false.
      end
