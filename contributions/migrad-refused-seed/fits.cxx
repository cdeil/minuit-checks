// Generated fits with a known minimum of 0. One line per fit, with exact (hexadecimal) numbers.
// usage: fits SET FITS STRATEGY GRADIENT(0|1|2)
// SET: one   every parameter has a lower or an upper limit or (not the first) none, convex function
//      two   every parameter has two limits, convex function
//      free  no limits, convex function
//      well  no limits, double wells a (z^2 - 1)^2 with starts near the maximum z = 0
// GRADIENT: 0 numerical, 1 gradient from the user, 2 gradient and Hessian from the user
// The convex functions are 0.5 d A d + lambda d + quartic, d = z - zmin. lambda is not 0 only for a minimum at a limit and has
// the sign of the allowed direction, so zmin is the minimum within the limits by the Kuhn-Tucker conditions.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <stdexcept>
#include <string>
using namespace ROOT::Minuit2;
struct Fcn : FCNBase {
   unsigned n = 0;
   int gradient = 0;
   bool well = false;
   double quartic = 0;
   std::vector<double> A, zm, lambda, s;
   mutable long calls = 0, other = 0;
   double Row(const std::vector<double> &p, unsigned i) const
   {
      double row = 0;
      for (unsigned j = 0; j < n; ++j)
         row += A[i * n + j] * (p[j] / s[j] - zm[j]);
      return row;
   }
   double Value(const std::vector<double> &p) const
   {
      double f = 0;
      for (unsigned i = 0; i < n; ++i) {
         const double z = p[i] / s[i], d = z - zm[i];
         f += well ? A[i * n + i] * (z * z - 1) * (z * z - 1) : 0.5 * d * Row(p, i) + lambda[i] * d + quartic * d * d * d * d;
      }
      return f;
   }
   double operator()(const std::vector<double> &p) const override
   {
      if (++calls > 50000)
         throw std::runtime_error("calls");
      return Value(p);
   }
   bool HasGradient() const override { return gradient > 0; }
   bool HasHessian() const override { return gradient > 1; }
   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      if (++other > 50000)
         throw std::runtime_error("gradients");
      std::vector<double> g(n);
      for (unsigned i = 0; i < n; ++i) {
         const double z = p[i] / s[i], d = z - zm[i];
         g[i] = (well ? 4 * A[i * n + i] * z * (z * z - 1) : Row(p, i) + lambda[i] + 4 * quartic * d * d * d) / s[i];
      }
      return g;
   }
   std::vector<double> Hessian(const std::vector<double> &p) const override
   {
      std::vector<double> h(n * n);
      for (unsigned i = 0; i < n; ++i)
         for (unsigned j = 0; j < n; ++j) {
            const double z = p[i] / s[i], d = z - zm[i];
            if (well)
               h[i * n + j] = i == j ? A[i * n + i] * (12 * z * z - 4) / s[i] / s[i] : 0.;
            else
               h[i * n + j] = (A[i * n + j] + (i == j ? 12 * quartic * d * d : 0.)) / s[i] / s[j];
         }
      return h;
   }
   double Up() const override { return 1.; }
};
int main(int argc, char **argv)
{
   if (argc != 5)
      return 2;
   const std::string set = argv[1];
   const int nfits = std::atoi(argv[2]), strategy = std::atoi(argv[3]), gradient = std::atoi(argv[4]);
   if (nfits < 1 || nfits > 100000 || strategy < 0 || strategy > 2 || gradient < 0 || gradient > 2 ||
       (set != "one" && set != "two" && set != "free" && set != "well"))
      return 2;
   MnPrint::SetGlobalLevel(-1);
   for (int k = 0; k < nfits; ++k) {
      std::mt19937_64 rng(1000003ull * k + 17);
      auto u = [&](double a, double b) { return a + (b - a) * double(rng() >> 11) / 9007199254740992.; };
      auto gauss = [&] {
         const double a = u(0, 1), b = u(0, 1);
         return std::sqrt(-2 * std::log(1 - a)) * std::cos(6.283185307179586 * b);
      };
      Fcn fcn;
      const unsigned n = fcn.n = 1 + k % 4;
      fcn.gradient = gradient;
      fcn.well = set == "well";
      fcn.quartic = u(0, 1) < 0.3 ? 0.1 : 0.;
      std::vector<double> B(n * n), x(n);
      for (auto &b : B)
         b = gauss();
      fcn.A.assign(n * n, 0.);
      for (unsigned i = 0; i < n; ++i)
         for (unsigned j = 0; j < n; ++j) {
            for (unsigned l = 0; l < n; ++l)
               fcn.A[i * n + j] += 2. * B[i * n + l] * B[j * n + l] / n;
            fcn.A[i * n + j] += i == j ? 0.2 : 0.;
         }
      int where = 3;         // of the first parameter: 0 minimum at the limit, 1 near, 2 far, 3 no limit
      double closest = 1e300; // smallest start distance from a limit that is not 0, in units of the scale
      MnUserParameterState st;
      for (unsigned i = 0; i < n; ++i) {
         // the same number of random numbers for each parameter and set
         const double s = std::pow(10., u(-3, 3));
         fcn.s.push_back(s);
         const int w = int(u(0, 3));
         const double e1 = u(-3, 0), e2 = u(0, 2), l1 = u(0, 1), l2 = u(-2, 1);
         double zm = w == 0 ? 0. : std::pow(10., w == 1 ? e1 : e2);
         const double lambda = w == 0 && l1 < 0.7 ? std::pow(10., l2) : 0.;
         const double r = u(0, 1), a = u(-16, 2), width = std::pow(10., u(0, 3)), b = u(-6, 1), near = u(0, 0.1);
         const int et = int(u(0, 3)), side = u(0, 1) < 0.5 ? 1 : -1, startSide = u(0, 1) < 0.5 ? 1 : -1;
         const bool none = u(0, 1) < 0.25 && i > 0;
         const double g = gauss();
         double z = r < 0.8 ? std::pow(10., a) : r < 0.9 ? 0. : zm * (1 + near), dist = 0;
         int limits = 0;
         if (set == "one" && !none) {
            limits = side > 0 ? 1 : 2;
            dist = z;
            z *= side;
            zm *= side;
         } else if (set == "two") {
            limits = 3;
            zm = std::min(zm, 0.9 * width);
            dist = z = std::min(z, width);
            zm = side < 0 ? width - zm : zm;
            z = startSide < 0 ? width - z : z;
         } else if (set == "well") {
            dist = z;
            z *= side;
         } else {
            z = zm + 3 * g;
         }
         if (i == 0 && limits)
            where = w;
         if (dist > 0)
            closest = std::min(closest, dist);
         fcn.lambda.push_back(limits ? side * lambda : 0.);
         fcn.zm.push_back(zm);
         x[i] = z * s;
         const double error = et == 0 ? (x[i] != 0. ? 0.01 * std::fabs(x[i]) : 0.1) : et == 1 ? 0.1 * s : s * std::pow(10., b);
         const std::string name = "p" + std::to_string(i);
         st.Add(name, x[i], error);
         if (limits == 3)
            st.SetLimits(i, 0., s * width);
         else if (limits == 1)
            st.SetLowerLimit(i, 0.);
         else if (limits == 2)
            st.SetUpperLimit(i, 0.);
      }
      std::printf("%d %u %d %.3g ", k, n, where, closest);
      try {
         const FunctionMinimum min = MnMigrad(fcn, st, MnStrategy(unsigned(strategy)))();
         const auto v = min.UserState().Params(), err = min.UserState().Errors();
         std::printf("%d %a %a %ld %ld %d %d %d %a", int(min.IsValid()), fcn.Value(v), min.Edm(), fcn.calls, fcn.other, min.NFcn(),
                     int(min.States().size()), min.UserState().CovarianceStatus(), min.Fval());
         for (unsigned i = 0; i < n; ++i)
            std::printf(" %a %a", v[i], err[i]);
      } catch (const std::runtime_error &) {
         std::printf("-1 inf inf %ld %ld 0 0 0 inf", fcn.calls, fcn.other);
      }
      std::printf("\n");
   }
}
