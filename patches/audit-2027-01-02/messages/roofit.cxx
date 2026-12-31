// What a RooFit user gets as data and as text when a fit fails.
#include "RooAddition.h"
#include "RooFitResult.h"
#include "RooFormulaVar.h"
#include "RooMinimizer.h"
#include "RooRealVar.h"
#include "TError.h"
#include <cstdio>
#include <memory>
int main()
{
   for (int level : {-1, 0, 1}) {
      for (int which = 0; which < 3; ++which) {
         RooRealVar x("x", "x", -1.2, -10, 10), y("y", "y", 1, -10, 10);
         x.setError(.1); y.setError(.1);
         RooFormulaVar rosen("rosen", "100*(y-x*x)^2+(1-x)^2", {x, y});
         RooFormulaVar flat("flat", "(x-1)^2+0*y", {x, y});
         RooFormulaVar well("well", "(x*x-1)^2+0.3*x+y*y", {x, y});
         RooAbsReal &f = which == 0 ? static_cast<RooAbsReal &>(rosen) : which == 1 ? flat : well;
         if (which == 2) x.setVal(1);
         std::printf("--- PrintLevel(%d) %s\n", level, which == 0 ? "call limit" : which == 1 ? "y not used" : "MINOS new minimum"); std::fflush(stdout);
         RooMinimizer m(f);
         m.setPrintLevel(level);
         m.setErrorLevel(1);
         if (which == 0) { m.setMaxFunctionCalls(30); }
         int s = m.migrad();
         if (which == 2) m.minos(x);
         std::unique_ptr<RooFitResult> r(m.save());
         std::printf("migrad()=%d status()=%d covQual()=%d edm=%.3g x=%.3g", s, r->status(), r->covQual(), r->edm(), x.getVal());
         for (unsigned i = 0; i < r->numStatusHistory(); ++i) std::printf(" %s=%d", r->statusLabelHistory(i), r->statusCodeHistory(i));
         std::printf(" hasAsymError=%d getPrintLevel=%d\n", x.hasAsymError(), m.getPrintLevel()); std::fflush(stdout);
      }
   }
}
