C     SPDX-License-Identifier: GPL-2.0-or-later
      program native
      implicit none
      integer method
      double precision x,y,res(15),upper
      read(*,*) method,x,y,upper
      res=0.d0
      call runfit(method,x,y,upper,res)
      write(*,*) 'RESULT',res
      end

      subroutine record(x,y,f)
      double precision x,y,f
      write(*,*) 'VISIT',x,y,f
      end
