#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnPrint.h>

#include <cmath>
#include <iostream>
#include <random>

using namespace ROOT::Minuit2;

class TwoWells : public FCNBase {
public:
   TwoWells(double sx, double sy, double slope, double offset, unsigned int derivatives)
      : fSx(sx), fSy(sy), fSlope(slope), fOffset(offset), fDerivatives(derivatives)
   {
   }

   double operator()(const std::vector<double> &p) const override
   {
      const double x = p[0] / fSx;
      const double y = p[1] / fSy - fSlope * x;
      const double well = x * x - 1.;
      return fOffset + well * well + y * y;
   }
   double Up() const override { return 1.; }
   bool HasGradient() const override { return fDerivatives >= 1; }
   bool HasHessian() const override { return fDerivatives >= 2; }
   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      const double x = p[0] / fSx;
      const double y = p[1] / fSy - fSlope * x;
      return {(4. * x * (x * x - 1.) - 2. * fSlope * y) / fSx, 2. * y / fSy};
   }
   std::vector<double> Hessian(const std::vector<double> &p) const override
   {
      const double x = p[0] / fSx;
      const double mixed = -2. * fSlope / (fSx * fSy);
      return {(12. * x * x - 4. + 2. * fSlope * fSlope) / (fSx * fSx), mixed, mixed, 2. / (fSy * fSy)};
   }

private:
   double fSx;
   double fSy;
   double fSlope;
   double fOffset;
   unsigned int fDerivatives;
};

void PrintState(const MinimumState &state)
{
   const auto &error = state.Error();
   std::cout << ' ' << state.Fval() << ' ' << state.Edm() << ' ' << state.NFcn() << ' ' << error.GetStatus()
             << ' ' << error.Dcovar();
   for (unsigned int i = 0; i < state.Vec().size(); ++i)
      std::cout << ' ' << state.Vec()(i);
   for (unsigned int i = 0; i < error.InvHessian().size(); ++i)
      std::cout << ' ' << error.InvHessian().Data()[i];
}

void PrintFit(const FunctionMinimum &min, const char *phase, unsigned int i)
{
   std::cout << i << ' ' << phase << ' ' << min.IsValid() << ' ' << min.IsAboveMaxEdm() << ' '
             << min.HasReachedCallLimit() << ' ' << min.UserState().CovarianceStatus() << ' '
             << min.UserState().HasCovariance();
   for (double p : min.UserState().Params())
      std::cout << ' ' << p;
   for (double e : min.UserState().Errors())
      std::cout << ' ' << e;
   for (double c : min.UserCovariance().Data())
      std::cout << ' ' << c;
   std::cout << " seed";
   PrintState(min.Seed().State());
   std::cout << " states " << min.States().size();
   for (const auto &state : min.States())
      PrintState(state);
   std::cout << '\n';
}

int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::hexfloat;
   std::mt19937 gen(94821);
   for (unsigned int i = 0; i < 6000; ++i) {
      const double sx = std::pow(10., (static_cast<int>(gen() % 101) - 50) / 10.);
      const double sy = std::pow(10., (static_cast<int>(gen() % 101) - 50) / 10.);
      const double slope = (static_cast<int>(gen() % 161) - 80) / 100.;
      const double offset = i % 4 == 0 ? 1.e10 : i % 4 == 1 ? 1.e4 : 0.;
      const double x = (static_cast<int>(gen() % 81) - 40) / 100. * sx;
      const double y = (static_cast<int>(gen() % 121) - 60) / 100. * sy;
      TwoWells fcn(sx, sy, slope, offset, i % 3);
      MnUserParameters p;
      if (i % 5 == 0) {
         p.Add("x", x, 0.1 * sx, -2. * sx, 2. * sx);
         p.Add("y", y, 0.1 * sy, -2. * sy, 2. * sy);
      } else {
         p.Add("x", x, 0.1 * sx);
         p.Add("y", y, 0.1 * sy);
      }
      MnUserParameterState state(p);
      if (i % 7 == 0) {
         MnUserCovariance cov(2);
         cov(0, 0) = sx * sx;
         cov(1, 1) = sy * sy;
         cov(0, 1) = (i % 2 == 0 ? 0.75 : 1.5) * sx * sy;
         state.AddCovariance(cov);
      }
      auto minimum = MnMigrad(fcn, state, MnStrategy((i / 3) % 3))(500);
      PrintFit(minimum, "migrad", i);
      MnHesse((i / 4) % 4)(fcn, minimum, 600);
      PrintFit(minimum, "hesse", i);
   }
}
