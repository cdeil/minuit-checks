#include "Math/Functor.h"
#include "Minuit2/MinimumError.h"
#include "Minuit2/Minuit2Minimizer.h"
#include "Minuit2/MnMachinePrecision.h"
#include "Minuit2/MnPosDef.h"
#include "Minuit2/MnPrint.h"

#ifdef CHECK_ROOFIT
#include "RooAbsReal.h"
#include "RooFitResult.h"
#include "RooMinimizer.h"
#include "RooRealProxy.h"
#include "RooRealVar.h"
#endif

#include <cmath>
#include <iomanip>
#include <iostream>
#include <utility>
#include <string>

using ROOT::Minuit2::Minuit2Minimizer;

void MathMinimizer()
{
   const ROOT::Math::Functor bowl([](const double *p) { return 1.e5 + p[0] * p[0]; }, 1);
   for (int level : {0, 1, 3}) {
      Minuit2Minimizer min;
      min.SetPrintLevel(level);
      min.SetStrategy(0);
      min.SetFunction(bowl);
      min.SetLowerLimitedVariable(0, "x", 0., .001, 0.);
      const bool valid = min.Minimize();
      std::cout << "math line " << level << ' ' << valid << ' ' << min.Status() << ' ' << min.Edm() << ' '
                << min.X()[0] << '\n';
   }

   const ROOT::Math::Functor smallBox([](const double *p) { return (p[0] - .1) * (p[0] - .1) + p[1] * p[1]; }, 2);
   Minuit2Minimizer min;
   min.SetFunction(smallBox);
   min.SetPrintLevel(1);
   min.SetLimitedVariable(0, "x", .1, .01, 0., .2);
   min.SetLimitedVariable(1, "y", 0., .01, -.2, .2);
   const bool valid = min.Minimize();
   double lower = 0., upper = 0.;
   const bool minos = min.GetMinosError(0, lower, upper);
   const int first = min.Status();
   const int minosStatus = min.MinosStatus();
   const bool repeated = min.GetMinosError(0, lower, upper);
   const int repeat = min.Status();
   unsigned points = 16;
   double x[16], y[16];
   std::cout << "math clipped " << valid << ' ' << minos << ' ' << minosStatus << ' '
             << first << ' ' << repeated << ' ' << repeat << '\n';
   for (const auto &[requested, ambient] : {std::pair{-1, 1}, std::pair{2, 0}}) {
      min.SetPrintLevel(requested);
      const int previous = ROOT::Minuit2::MnPrint::SetGlobalLevel(ambient);
      std::cerr << "contour requested " << requested << " ambient " << ambient << '\n';
      const bool contour = min.Contour(0, 1, points, x, y);
      const int restored = ROOT::Minuit2::MnPrint::SetGlobalLevel(previous);
      std::cerr << "contour done\n";
      std::cout << "math contour " << requested << ' ' << ambient << ' ' << contour << ' ' << points << ' '
                << restored << '\n';
   }
}

void MatrixCorrection()
{
   using namespace ROOT::Minuit2;
   MnAlgebraicSymMatrix matrix(2);
   matrix(0, 0) = -1.;
   matrix(1, 0) = 0.;
   matrix(1, 1) = 1.;
   const int oldLevel = MnPrint::SetGlobalLevel(1);
   const auto result = MnPosDef{}(MinimumError(matrix, 0.), MnMachinePrecision{});
   MnPrint::SetGlobalLevel(oldLevel);
   std::cout << "matrix " << result.InvHessian()(0, 0) << ' ' << result.InvHessian()(1, 1) << ' '
             << result.IsMadePosDef() << ' ' << result.IsAccurate() << '\n';
}

#ifdef CHECK_ROOFIT
class Cost final : public RooAbsReal {
public:
   Cost(RooRealVar &x, RooRealVar &offset)
      : RooAbsReal("cost", "cost"), fX("x", "x", this, x), fOffset("offset", "offset", this, offset)
   {
   }

   Cost(const Cost &other, const char *name)
      : RooAbsReal(other, name), fX("x", this, other.fX), fOffset("offset", this, other.fOffset)
   {
   }

   TObject *clone(const char *name) const override { return new Cost(*this, name); }

private:
   double evaluate() const override
   {
      const double x = fX;
      const double v = x * x + static_cast<double>(fOffset);
      if (v < 0.)
         logEvalError("objective is outside the domain");
      return std::sqrt(v);
   }

   RooRealProxy fX;
   RooRealProxy fOffset;
};

void RooFitMinimizer()
{
   for (int level : {-1, 1}) {
      RooRealVar x("x", "x", .25, -2., 2.);
      RooRealVar offset("offset", "offset", 1.);
      offset.setConstant(true);
      Cost cost(x, offset);
      RooMinimizer min(cost);
      min.setMinimizerType("Minuit2");
      min.setPrintLevel(level);
      min.setPrintEvalErrors(-1);
      min.setStrategy(0);
      const int valid = min.migrad();
      const auto begin = min.evalCounter();
      offset.setVal(-100.);
      const int invalid = min.migrad();
      const auto saved = min.save();
      const auto underlying = min.lastMinuitFit();
      std::cout << "roofit " << level << ' ' << valid << ' ' << invalid << ' ' << saved->status() << ' '
                << underlying->status() << ' ' << min.evalCounter() - begin << ' ' << saved->numInvalidNLL() << ' '
                << saved->numStatusHistory() << '\n';
   }
}
#endif

int main()
{
   std::cout << std::setprecision(17);
   MathMinimizer();
   MatrixCorrection();
#ifdef CHECK_ROOFIT
   RooFitMinimizer();
#endif
}
