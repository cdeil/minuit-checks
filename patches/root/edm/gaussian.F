C     SPDX-License-Identifier: GPL-2.0-or-later
#include "minuit/pilot.h"
      program gaussian
#include "minuit/d506dp.inc"
#include "minuit/d506cm.inc"
      external objective,unused
      double precision start,step,goal,sigma,offset
      integer strategy,shifted
      common /model/ goal,sigma,offset
   10 read(*,*,end=20) strategy,start,step,goal,sigma,shifted
      offset=0.d0
      if (shifted.eq.1) offset=(start-goal)**2
      call mninit(5,6,7)
      isw(5)=-1
      up=0.5d0
      istrat=strategy
      call mnparm(1,'mu',start,step,-3.d0,3.d0,ierr)
      if (ierr.ne.0) stop 2
      nfcnmx=305
      epsi=0.1d0*up
      apsi=epsi
      isw(1)=0
      call mnmigr(objective,unused)
      call mnwerr
      print *, 'fit ',u(1),werr(1),isw(4),edm,nfcn
      goto 10
   20 end

      subroutine objective(n,g,f,p,flag,futil)
      integer n,flag
      double precision g(*),p(*),f,goal,sigma,offset
      common /model/ goal,sigma,offset
      external futil
      f=((p(1)-goal)**2-offset)/(2.d0*sigma*sigma)
      end

      subroutine unused
      end

      logical function intrac(dummy)
      double precision dummy
      intrac=.false.
      end
