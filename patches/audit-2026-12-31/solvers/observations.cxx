#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/FumiliFCNBase.h>
#include <Minuit2/FumiliMinimizer.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnMinimize.h>
#include <Minuit2/MnParabolaFactory.h>
#include <Minuit2/MnPrint.h>

#include <cmath>
#include <iomanip>
#include <iostream>

using namespace ROOT::Minuit2;

namespace {

class Cusp : public FCNBase {
public:
   double operator()(const std::vector<double> &x) const override
   {
      return std::abs(x[0] - 1.) + std::abs(x[1] - 2.);
   }
   double Up() const override { return 1.; }
};

class CountingSquare : public FumiliFCNBase {
public:
   CountingSquare() : FumiliFCNBase(1) {}

   double operator()(const std::vector<double> &x) const override
   {
      ++calls;
      return x[0] * x[0];
   }

   void EvaluateAll(const std::vector<double> &x) override
   {
      SetFCNValue(x[0] * x[0]);
      Gradient()[0] = 2. * x[0];
      Hessian()[0] = 2.;
   }

   double Up() const override { return 1.; }
   mutable unsigned int calls = 0;
};

} // namespace

int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(12);

   const Cusp cusp;
   MnUserParameterState twoParameters;
   twoParameters.Add("x", -2., 0.1);
   twoParameters.Add("y", -2., 0.1);
   const auto migrad = MnMigrad(cusp, twoParameters, MnStrategy{0})(400, 0.01);
   const auto combined = MnMinimize(cusp, twoParameters, MnStrategy{0})(400, 0.01);
   std::cout << "Available budget MIGRAD valid=" << migrad.IsValid() << " f=" << migrad.Fval()
             << " calls=" << migrad.NFcn() << " combined valid=" << combined.IsValid()
             << " f=" << combined.Fval() << " calls=" << combined.NFcn() << '\n';

   for (double offset : {0., 0x1p44, 0x1p48, 0x1p50}) {
      // Values of 16*x*x - 6*x + offset are exactly representable at these three points.
      const auto parabola = MnParabolaFactory{}(MnPoint(0., offset), MnPoint(0.125, offset - 0.5), MnPoint(0.375, offset));
      std::cout << "Interpolation offset=" << offset << " a=" << parabola.A() << " b=" << parabola.B()
                << " x_min=" << parabola.Min() << '\n';
   }

   CountingSquare objective;
   MnUserParameterState oneParameter;
   oneParameter.Add("x", 0., 0.1);
   FumiliMinimizer fumili;
   fumili.SetMethod("ls");
   const auto minimum = fumili.Minimize(objective, oneParameter, MnStrategy{0}, 200, 0.1);
   std::cout << "Stationary FUMILI valid=" << minimum.IsValid() << " EDM=" << minimum.Edm()
             << " NFcn=" << minimum.NFcn() << " objective calls=" << objective.calls << '\n';
}
