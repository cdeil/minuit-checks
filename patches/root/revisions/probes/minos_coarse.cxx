// Random fits of a function computed in single precision, with a user precision, followed by MINOS and a contour.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>

using namespace ROOT::Minuit2;

struct FloatFcn : FCNBase {
   std::vector<float> a, c, b;
   float offset = 0;
   int kind = 0; // 0 quadratic, 1 quartic, 2 Rosenbrock-like
   double operator()(const std::vector<double> &p) const override
   {
      float s = offset;
      const unsigned n = p.size();
      for (unsigned i = 0; i < n; ++i) {
         float d = float(p[i]) - c[i];
         s += a[i] * d * d;
         if (kind == 1)
            s += 0.1f * a[i] * d * d * d * d;
         if (i + 1 < n) {
            float e = float(p[i + 1]) - c[i + 1];
            s += kind == 2 ? 10 * b[i] * (e - d * d) * (e - d * d) : b[i] * d * e;
         }
      }
      return s;
   }
   double Up() const override { return 1.; }
};

int main(int argc, char **argv)
{
   const double eps = argc > 1 ? std::atof(argv[1]) : 1e-7;
   const int nfits = argc > 2 ? std::atoi(argv[2]) : 3000;
   const float omax = argc > 3 ? std::atof(argv[3]) : 3;
   MnPrint::SetGlobalLevel(-1);
   std::mt19937 rng(7);
   std::uniform_real_distribution<float> u(0, 1);
   int valid = 0, minosOk = 0, contourOk = 0, hesseOk = 0;
   for (int k = 0; k < nfits; ++k) {
      const unsigned n = 2 + k % 3;
      FloatFcn fcn;
      fcn.offset = std::pow(10.f, omax * u(rng));
      fcn.kind = (k / 3) % 3; // a function value of 1 to 1000 at the minimum, like a chi-square
      MnUserParameterState state;
      for (unsigned i = 0; i < n; ++i) {
         fcn.a.push_back(0.5f + 20 * u(rng));
         fcn.c.push_back(-3 + 6 * u(rng));
         fcn.b.push_back(0.5f * u(rng));
         state.Add("p" + std::to_string(i), -3 + 6 * u(rng), 0.1 + u(rng));
      }
      if (eps > 0)
         state.SetPrecision(eps);
      MnMigrad migrad(fcn, state);
      FunctionMinimum min = migrad();
      if (!min.IsValid())
         continue;
      ++valid;
      MnMinos minos(fcn, min);
      MinosError me = minos.Minos(0);
      minosOk += me.IsValid();
      MnContours contours(fcn, min);
      auto pts = contours(0, 1, 8);
      contourOk += pts.size() == 8;
      MnUserParameterState h = MnHesse{}(fcn, min.UserState());
      hesseOk += h.IsValid() && h.HasCovariance();
   }
   std::printf("offset up to 1e%g, precision %g: %d fits, %d valid; MINOS valid in %d, contour with 8 points in %d, HESSE on the state in %d\n", omax, eps,
               nfits, valid, minosOk, contourOk, hesseOk);
}
