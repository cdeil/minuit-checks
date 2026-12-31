// What ROOT::Fit::Fitter and RooMinimizer report, against the calls that the function itself counted.
#include <Fit/Fitter.h>
#include <Math/Functor.h>
#include <Math/Minimizer.h>
#include <RooAbsReal.h>
#include <RooGlobalFunc.h>
#include <RooMinimizer.h>
#include <RooRealProxy.h>
#include <RooRealVar.h>
#include <RooMsgService.h>
#include <iostream>
#include <memory>

namespace {
int calls = 0;
class Counted : public RooAbsReal {
public:
   Counted(RooAbsReal &x, RooAbsReal &y) : RooAbsReal("f", "f"), fX("x", "x", this, x), fY("y", "y", this, y) {}
   Counted(const Counted &o, const char *n = nullptr) : RooAbsReal(o, n), fX("x", this, o.fX), fY("y", this, o.fY) {}
   TObject *clone(const char *n) const override { return new Counted(*this, n); }
   double defaultErrorLevel() const override { return 0.5; }

private:
   double evaluate() const override
   {
      ++calls;
      const double x = fX, y = fY;
      return (x - 1) * (x - 1) + (y - x) * (y - x) + 0.1 * x * x * x * x;
   }
   RooRealProxy fX, fY;
};
} // namespace

int main()
{
   for (const char *algorithm : {"Migrad", "Combined", "Simplex", "Scan"}) {
      calls = 0;
      ROOT::Math::Functor f([](const double *p) { ++calls; return (p[0] - 1) * (p[0] - 1) + (p[1] - p[0]) * (p[1] - p[0]) + 0.1 * p[0] * p[0] * p[0] * p[0]; }, 2);
      ROOT::Fit::Fitter fitter;
      double start[] = {3, 3};
      fitter.Config().SetMinimizer("Minuit2", algorithm);
      fitter.SetFCN(f, start);
      for (bool minos : {false, true}) {
         calls = 0;
         fitter.Config().SetMinosErrors(minos);
         fitter.FitFCN();
         std::cout << "Fitter " << algorithm << (minos ? " with MINOS" : "") << ": calls " << calls << ", FitResult::NCalls "
                   << fitter.Result().NCalls() << ", Minimizer::NCalls " << fitter.GetMinimizer()->NCalls() << '\n';
      }
   }
   RooMsgService::instance().setGlobalKillBelow(RooFit::ERROR);
   RooRealVar x("x", "", 3, -10, 10), y("y", "", 3, -10, 10);
   x.setError(0.1);
   y.setError(0.1);
   Counted f(x, y);
   RooMinimizer m(f);
   m.setPrintLevel(-1);
   calls = 0;
   int before = m.evalCounter();
   const auto print = [&](const char *op) {
      std::cout << "RooMinimizer " << op << ": calls " << calls << ", evalCounter " << m.evalCounter() - before << ", NCalls "
                << m.fitter()->GetMinimizer()->NCalls() << '\n';
      calls = 0;
      before = m.evalCounter();
   };
   m.minimize("Minuit2", "Migrad");
   print("migrad");
   m.hesse();
   print("hesse");
   m.minos();
   print("minos");
}
