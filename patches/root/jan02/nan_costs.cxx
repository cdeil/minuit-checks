// Costs that return NaN outside their domain: where does MIGRAD call them with NaN parameters?
//
// usage: nan_costs <starts per case> [strategy] [inf]
//
// Each fit is a sum of Poisson terms with linear rates, or one of a few other functions with a domain. The reference
// is the same fit with limits, started at the true values. "inf" returns +infinity instead of NaN.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <limits>
#include <random>
#include <string>
#include <vector>
using namespace ROOT::Minuit2;
using V = std::vector<double>;

struct Fcn : FCNBase {
   std::function<double(const V &)> f;
   bool inf = false;
   mutable long calls = 0, nanInput = 0, nanValue = 0;
   double Up() const override { return 0.5; }
   double operator()(const V &p) const override
   {
      ++calls;
      for (double x : p)
         if (!std::isfinite(x)) {
            ++nanInput;
            break;
         }
      const double y = f(p);
      nanValue += !std::isfinite(y);
      return std::isnan(y) && inf ? std::numeric_limits<double>::infinity() : y;
   }
};

int main(int argc, char **argv)
{
   const int starts = argc > 1 ? std::atoi(argv[1]) : 100;
   const int strategy = argc > 2 ? std::atoi(argv[2]) : 1;
   const bool inf = argc > 3 && std::string(argv[3]) == "inf";
   MnPrint::SetGlobalLevel(-1);
   std::mt19937 rng(11);
   auto uni = [&](double a, double b) { return a + (b - a) * (rng() / 4294967296.); };
   std::printf("family\tn\tfits\tvalid\tcorrect\tvalid_wrong\tcalls\tnan_input_calls\tnan_value_calls\tfits_with_nan_input\n");
   for (int family = 0; family < 10; ++family) {
      for (int n : {1, 2, 3, 5, 10, 20}) {
         long valid = 0, good = 0, wrong = 0, calls = 0, nanIn = 0, nanVal = 0, withNan = 0;
         for (int k = 0; k < starts; ++k) {
            Fcn fcn;
            fcn.inf = inf;
            V truth(n), start(n), step(n);
            std::vector<V> a;
            V y;
            for (auto &t : truth)
               t = uni(3, 30);
            // overlapping triangles, 5 n bins
            for (int i = 0; i < 5 * n; ++i) {
               V row(n);
               double mu = 0;
               for (int j = 0; j < n; ++j) {
                  row[j] = n == 1 ? 1. : std::max(0., 1. - std::fabs(i * (n - 1.) / (5 * n - 1.) - j));
                  mu += row[j] * truth[j];
               }
               a.push_back(row);
               y.push_back(std::floor(std::max(0., mu + std::sqrt(mu) * uni(-1.5, 1.5))) + 1);
            }
            switch (family) {
            case 0: // Poisson with linear rates, far start
            case 1: // the same, near start
               fcn.f = [=](const V &p) {
                  double s = 0;
                  for (size_t i = 0; i < y.size(); ++i) {
                     double mu = 0;
                     for (int j = 0; j < n; ++j)
                        mu += a[i][j] * p[j];
                     s += mu - y[i] * std::log(mu);
                  }
                  return s;
               };
               break;
            case 2: // x - t log x per parameter
               fcn.f = [=](const V &p) {
                  double s = 0;
                  for (int j = 0; j < n; ++j)
                     s += p[j] - truth[j] * std::log(p[j]);
                  return s;
               };
               break;
            case 3: // widths of normal distributions, with a square root that ends the domain
               fcn.f = [=](const V &p) {
                  double s = 0;
                  for (int j = 0; j < n; ++j)
                     s += 5 * (std::log(p[j]) + truth[j] / p[j]) + 0 * std::sqrt(p[j]);
                  return s;
               };
               break;
            case 4: // a wall 0.02 errors from the minimum
               fcn.f = [=](const V &p) {
                  double s = 0;
                  for (int j = 0; j < n; ++j)
                     s += (p[j] - truth[j]) * (p[j] - truth[j]) / 2 + 0.01 * std::pow(p[j] - truth[j], 4) +
                          0 * std::sqrt(p[j] - truth[j] + 0.02);
                  return s;
               };
               break;
            case 5: // coupled domain: the sum of the parameters has to stay below a bound
               fcn.f = [=](const V &p) {
                  double s = 0, t = 0, b = 0;
                  for (int j = 0; j < n; ++j) {
                     s += p[j] - truth[j] * std::log(p[j]);
                     t += p[j];
                     b += truth[j];
                  }
                  return s + 0 * std::log(b + 1 - t);
               };
               break;
            case 6: // a hole on the way: MIGRAD has to stop in front of it or step over it
               fcn.f = [=](const V &p) {
                  double s = 0;
                  for (int j = 0; j < n; ++j)
                     s += 0.1 * (p[j] - truth[j]) * (p[j] - truth[j]) + 0.001 * std::pow(p[j] - truth[j], 4);
                  return s > 20 && s < 60 ? std::nan("") : s;
               };
               break;
            case 7: // undefined at one of 50 points, chosen by a hash of the parameters
               fcn.f = [=](const V &p) {
                  double s = 0;
                  std::uint64_t h = 1469598103934665603ull;
                  for (int j = 0; j < n; ++j) {
                     s += p[j] - truth[j] * std::log(p[j]);
                     std::uint64_t bits;
                     std::memcpy(&bits, &p[j], sizeof bits);
                     h = (h ^ bits) * 1099511628211ull;
                     h ^= h >> 29;
                  }
                  return h % 50 ? s : std::nan("");
               };
               break;
            case 8: // starts within a numerical step of the end of the domain
               fcn.f = [=](const V &p) {
                  double s = 0;
                  for (int j = 0; j < n; ++j)
                     s += p[j] - truth[j] * std::log(p[j]);
                  return s;
               };
               break;
            default: // the minimum is at infinity outside the domain, at the wall: no result is right
               fcn.f = [=](const V &p) {
                  double s = 0;
                  for (int j = 0; j < n; ++j)
                     s += p[j] + 0 * std::sqrt(p[j] - 1);
                  return s;
               };
            }
            for (int j = 0; j < n; ++j) {
               start[j] = family == 0 || family == 6 ? 100. : family == 4 ? truth[j] + uni(0.5, 20) : truth[j] * uni(0.2, 3);
               if (family == 5)
                  start[j] = truth[j] * uni(0.1, 0.9);
               if (family == 8)
                  start[j] = std::pow(10., uni(-6, -1));
               if (family == 9)
                  start[j] = uni(2, 30);
               step[j] = 0.01 * start[j] + (k % 2) * uni(0, 0.3) * start[j];
            }
            if (std::isnan(fcn.f(start)))
               continue;
            // reference: start from the truth, tight tolerance, with limits where the domain is a box
            V best = truth;
            if (family == 0 || family == 1) {
               MnUserParameterState s;
               for (int j = 0; j < n; ++j)
                  s.Add("p" + std::to_string(j), truth[j], 0.1, 0., 1e3);
               Fcn r = fcn;
               r.inf = true;
               best = MnMigrad(r, s, MnStrategy(2))(100000, 1e-3).UserState().Params();
            }
            MnUserParameterState s;
            for (int j = 0; j < n; ++j)
               s.Add("p" + std::to_string(j), start[j], step[j]);
            const FunctionMinimum min = MnMigrad(fcn, s, MnStrategy(strategy))();
            const double excess = fcn.f(min.UserState().Params()) - fcn.f(best);
            const bool ok = family < 9 && excess <= 0.005;
            valid += min.IsValid();
            good += min.IsValid() && ok;
            wrong += min.IsValid() && !ok;
            std::fprintf(stderr, "%d %d %d %d\n", family, n, k, min.IsValid() ? 1 + ok : 0); // 2 good, 1 wrong
            calls += fcn.calls;
            nanIn += fcn.nanInput;
            nanVal += fcn.nanValue;
            withNan += fcn.nanInput > 0;
         }
         std::printf("%d\t%d\t%d\t%ld\t%ld\t%ld\t%ld\t%ld\t%ld\t%ld\n", family, n, starts, valid, good, wrong, calls,
                     nanIn, nanVal, withNan);
      }
   }
}
