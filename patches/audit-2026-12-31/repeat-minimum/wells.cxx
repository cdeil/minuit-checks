// Random chains of three to five wells. Independent of the polynomial in grid.cxx.
// Each fit requests MINOS for every free parameter in turn, as Fitter does,
// then repeats the requests and finally refits. With a second argument 1, 2 or 3 it
// stops at the first failure after a new minimum and tries one recovery instead:
// 1 Minimize, 2 ReleaseVariable and Minimize, 3 GetMinosError.
#include "Math/Functor.h"
#include "Minuit2/Minuit2Minimizer.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>

struct Random {
   std::uint64_t s;
   double operator()(double lo, double hi)
   {
      s += 0x9e3779b97f4a7c15ULL;
      std::uint64_t z = s;
      z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
      z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
      z ^= z >> 31;
      return lo + (hi - lo) * ((z >> 11) * 0x1.0p-53);
   }
};

int main(int argc, char **argv)
{
   const int fits = argc > 1 ? std::atoi(argv[1]) : 2000;
   const int recovery = argc > 2 ? std::atoi(argv[2]) : 0;
   const unsigned dims[] = {1, 2, 3, 5, 10};
   for (unsigned dim : dims) {
      for (int id = 0; id < fits; ++id) {
         Random r{1000003ULL * dim + 7919ULL * id};
         const unsigned wells = 3 + unsigned(r(0, 3));
         const double width = r(0.03, 0.3), up = r(0.3, 2.), link = r(-0.8, 0.8);
         std::vector<std::vector<double>> center(wells, std::vector<double>(dim, 0.)), curve = center;
         std::vector<double> depth(wells, 0.), scale(dim);
         for (double &s : scale)
            s = std::pow(10., r(-2, 2));
         for (unsigned k = 0; k < wells; ++k) {
            for (unsigned i = 0; i < dim; ++i) {
               center[k][i] = k ? center[k - 1][i] + (i ? r(-1, 1) : r(0.8, 2.5)) : 0.;
               curve[k][i] = r(0.5, 3.);
            }
            depth[k] = k ? depth[k - 1] - r(0.05, 1.2) : 0.;
         }
         unsigned calls = 0;
         auto eval = [&](const double *p) {
            std::vector<double> q(wells);
            for (unsigned k = 0; k < wells; ++k) {
               q[k] = depth[k];
               double last = 0;
               for (unsigned i = 0; i < dim; ++i) {
                  const double d = p[i] / scale[i] - center[k][i];
                  q[k] += curve[k][i] * d * d + (i ? link * 0.5 * d * last : 0.);
                  last = d;
               }
            }
            const double low = *std::min_element(q.begin(), q.end());
            double sum = 0;
            for (double v : q)
               sum += std::exp((low - v) / width);
            return low - width * std::log(sum);
         };
         ROOT::Math::Functor loss([&](const double *p) { ++calls; return eval(p); }, dim);
         ROOT::Minuit2::Minuit2Minimizer fit(ROOT::Minuit2::kMigrad);
         fit.SetFunction(loss);
         fit.SetPrintLevel(-1);
         fit.SetStrategy(id % 3);
         fit.SetTolerance(0.01);
         fit.SetErrorDef(up);
         const bool limits = r(0, 1) < 0.4;
         const int fixed = dim > 2 && r(0, 1) < 0.3 ? int(dim) - 1 : -1;
         for (unsigned i = 0; i < dim; ++i) {
            const double x = scale[i] * r(-0.05, 0.05), step = 0.05 * scale[i];
            if (int(i) == fixed)
               fit.SetFixedVariable(i, "p" + std::to_string(i), x);
            else if (limits && i % 2 == 0)
               fit.SetLimitedVariable(i, "p" + std::to_string(i), x, step, -scale[i] * r(1, 15), scale[i] * r(1, 15));
            else
               fit.SetVariable(i, "p" + std::to_string(i), x, step);
         }
         const unsigned free = dim - (fixed >= 0);
         const bool good = fit.Minimize();
         auto report = [&](const char *what, int i, bool ok, double lo, double hi) {
            unsigned stuck = 0;
            for (unsigned j = 0; j < dim; ++j)
               stuck += int(j) != fixed && fit.IsFixedVariable(j);
            // dim id what par ok status MinosStatus lo hi MinValue F(X) free-NFree stuck limits x0 err0 calls
            std::printf("%u %d %s %d %d %d %d %a %a %a %a %d %u %d %a %a %u\n", dim, id, what, i, ok, fit.Status(),
                        fit.MinosStatus(), lo, hi, fit.MinValue(), eval(fit.X()), int(free) - int(fit.NFree()), stuck,
                        limits, fit.X()[0], fit.Errors()[0], calls);
         };
         report("fit", -1, good, 0, 0);
         if (!good)
            continue;
         for (const char *pass : {"first", "second"})
            for (unsigned i = 0; i < dim; ++i) {
               if (int(i) == fixed)
                  continue;
               double lo = 0, hi = 0;
               const bool ok = fit.GetMinosError(i, lo, hi);
               report(pass, i, ok, lo, hi);
               if (recovery && !ok && (fit.MinosStatus() & 8)) {
                  if (recovery == 2)
                     fit.ReleaseVariable(i);
                  const bool done = recovery == 3 ? fit.GetMinosError(i, lo, hi) : fit.Minimize();
                  report("recovery", i, done, lo, hi);
                  goto next;
               }
            }
         {
            const bool again = fit.Minimize();
            report("refit", -1, again, 0, 0);
         }
      next:;
      }
   }
}
