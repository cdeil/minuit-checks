// The same polynomial seen through ROOT::Fit::Fitter and RooMinimizer.
// Run with the root executable of each full build: root.exe -b -q -l consumers.C
#include "Fit/Fitter.h"
#include "Math/Functor.h"
#include "RooFitResult.h"
#include "RooFormulaVar.h"
#include "RooMinimizer.h"
#include "RooMsgService.h"
#include "RooRealVar.h"

#include <cstdio>
#include <memory>

double Poly(double x)
{
   return x * x * (3. / 16. + x * (-61. / 48. + x * (113. / 64. + x * (-37. / 40. + x / 6.))));
}

void consumers()
{
   gErrorIgnoreLevel = kFatal;
   {
      // The first parameter is an independent parabola around 0.5.
      ROOT::Math::Functor f([](const double *p) { return Poly(p[1]) + (p[0] - 0.5) * (p[0] - 0.5); }, 2);
      ROOT::Fit::Fitter fitter;
      double start[] = {0.4, 0.};
      fitter.Config().SetParamsSettings(2, start);
      fitter.Config().ParSettings(0).SetStepSize(0.01);
      fitter.Config().ParSettings(1).SetStepSize(0.01);
      fitter.Config().SetMinimizer("Minuit2", "Migrad");
      fitter.Config().MinimizerOptions().SetErrorDef(0.2);
      fitter.Config().MinimizerOptions().SetTolerance(0.01);
      fitter.SetFCN(f, start, 10, 1);
      fitter.FitFCN();
      const bool ok = fitter.CalculateMinosErrors();
      const auto &r = fitter.Result();
      std::printf("Fitter       ok=%d status=%d x=%.6f MinFcnValue=%.6f F(x)=%.6f free=%u Ndf=%u error=%.6f valid=%d calls=%u\n",
                  ok, r.Status(), r.Parameter(1), r.MinFcnValue(),
                  Poly(r.Parameter(1)) + (r.Parameter(0) - 0.5) * (r.Parameter(0) - 0.5), r.NFreeParameters(), r.Ndf(),
                  r.ParError(1), r.IsValid(), r.NCalls());
   }
   {
      RooMsgService::instance().setGlobalKillBelow(RooFit::FATAL);
      RooRealVar x("x", "x", 0., -3., 5.);
      x.setError(0.01);
      RooFormulaVar f("f", "x*x*(3./16.+x*(-61./48.+x*(113./64.+x*(-37./40.+x/6.))))", RooArgList(x));
      RooMinimizer m(f);
      m.setPrintLevel(-1);
      m.setErrorLevel(0.2);
      m.setEps(0.01);
      m.setStrategy(1);
      m.migrad();
      auto report = [&](const char *what, int status) {
         std::unique_ptr<RooFitResult> r{m.save()};
         std::printf("RooMinimizer %s status=%d x=%.6f minNll=%.6f F(x)=%.6f error=%.6f covQual=%d\n", what, status,
                     x.getVal(), r->minNll(), Poly(x.getVal()), x.getError(), r->covQual());
      };
      report("minos ", m.minos());
      report("again ", m.minos());
      report("migrad", m.migrad());
   }
}
