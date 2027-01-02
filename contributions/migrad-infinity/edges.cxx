// Realistic fits with an undefined region, and ordinary fits as a control.
//
// usage: edges <fits per family> [strategy] [nan|inf|-inf]   table on stdout, one line per fit on stderr
//
// Families: 0 peak on a background, Poisson, background started at 0 (on the edge), 1 the same started inside,
// 2 exponential decay on a background, Poisson, 3 straight line, Poisson, negative at one end, 4 least squares with
// a*sqrt(x - t) + c, 5 least squares with a*log(x - t) + c, 6 unbinned fit of a fraction and a peak, 7 family 1 started
// outside of the domain. Control, never undefined: 10 Gaussian peak, 11 polynomial, 12 decay, all least squares,
// 13 Rosenbrock, 14 Poisson with a log-linear rate, 15 families 0 and 2 with limits on all parameters.
// Right: valid and within 0.01 Up of the best of reference fits with limits inside the domain, which start at the truth
// and at the start values. The reference fits use the same build, so they are written to the output and compared.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <random>
#include <string>
#include <vector>
#include "where.h"
using namespace ROOT::Minuit2;
using V = std::vector<double>;
struct Fcn : FCNBase {
   std::function<double(const V &)> f;
   double outside = NAN, up = 1;
   mutable std::string first = "-"; // who made the first call with a non-finite parameter
   mutable long calls = 0, badInput = 0, undefined = 0;
   double Up() const override { return up; }
   double operator()(const V &p) const override {
      ++calls;
      if (std::any_of(p.begin(), p.end(), [](double x) { return !std::isfinite(x); }) && !badInput++) first = where();
      const double y = f(p);
      if (std::isfinite(y)) return y;
      ++undefined;
      return outside;
   }
};
struct Problem { V truth, start, step, lo, hi; std::function<double(const V &)> f; double up = 1; bool limits = false; };
struct Rng {
   std::mt19937 g;
   explicit Rng(unsigned s) : g(s) {}
   double uni(double a, double b) { return a + (b - a) * ((g() + 0.5) / 4294967296.); }
   double gaus() { return std::sqrt(-2 * std::log(uni(0, 1))) * std::cos(2 * M_PI * uni(0, 1)); }
   double poisson(double mu) { double l = std::exp(-mu), p = 1; int k = 0; do { ++k; p *= uni(0, 1); } while (p > l); return k - 1; }
};
using Model = std::function<double(double, const V &)>;
Model peak = [](double x, const V &p) { const double z = (x - p[1]) / p[2]; return p[0] * std::exp(-0.5 * z * z) + p[3]; };
Model decay = [](double x, const V &p) { return p[0] * std::exp(-x / p[1]) + p[2]; };
Model line = [](double x, const V &p) { return p[0] + p[1] * x; };

Problem make(int family, int k) {
   Rng r(1000 * family + k + 7);
   Problem q; V xs, ys; const int n = 50;
   for (int i = 0; i < n; ++i) xs.push_back(10. * i / (n - 1));
   auto poisson = [&](Model m) {
      for (double x : xs) ys.push_back(r.poisson(std::max(0., m(x, q.truth))));
      q.f = [=](const V &p) { double s = 0; for (size_t i = 0; i < xs.size(); ++i) { const double mu = m(xs[i], p); if (!(mu > 0)) return double(NAN); s += mu - ys[i] * std::log(mu); } return 2 * s; };
   };
   auto lsq = [&](Model m, double sigma) {
      for (double x : xs) ys.push_back(m(x, q.truth) + sigma * r.gaus());
      q.f = [=](const V &p) { double s = 0; for (size_t i = 0; i < xs.size(); ++i) { const double z = (ys[i] - m(xs[i], p)) / sigma; s += z * z; } return s; };
   };
   const bool two = k % 2;
   int g = family == 15 ? (two ? 0 : 2) : family;
   switch (g) {
   case 0: case 1: case 7:
      q.truth = {r.uni(5, 50), r.uni(3, 7), r.uni(0.5, 1.5), r.uni(0.05, 2)};
      poisson(peak);
      q.start = {q.truth[0] * r.uni(0.3, 2), q.truth[1] + r.uni(-0.7, 0.7), q.truth[2] * r.uni(0.5, 2), g == 0 ? 0. : g == 1 ? q.truth[3] * r.uni(0.05, 4) : -r.uni(0.01, 1)};
      q.lo = {0, 0, 0.05, 1e-9}; q.hi = {1e3, 10, 10, 1e3}; break;
   case 2:
      q.truth = {r.uni(10, 60), r.uni(0.7, 3), r.uni(0.05, 2)};
      poisson(decay);
      q.start = {q.truth[0] * r.uni(0.3, 3), q.truth[1] * r.uni(0.3, 3), two ? 0. : q.truth[2] * r.uni(0.05, 4)};
      q.lo = {0, 0.01, 1e-9}; q.hi = {1e4, 1e3, 1e3}; break;
   case 3: {
      const double end = r.uni(0.2, 2); q.truth = {r.uni(3, 30), 0}; q.truth[1] = (end - q.truth[0]) / 10;
      poisson(line);
      q.start = {q.truth[0] * r.uni(0.5, 3), 0.}; if (two) q.start[1] = -0.099 * q.start[0];
      q.lo = {1e-9, -1e3}; q.hi = {1e3, 1e3}; break; }
   case 4: case 5: {
      for (double &x : xs) x += 1;
      const bool root = g == 4; q.truth = {r.uni(0.5, 5), root ? r.uni(0.3, 0.98) : r.uni(0.3, 0.95), r.uni(-2, 2)};
      lsq([root](double x, const V &p) { return p[0] * (root ? std::sqrt(x - p[1]) : std::log(x - p[1])) + p[2]; }, 0.1 * r.uni(0.3, 1));
      q.start = {q.truth[0] * r.uni(0.3, 3), two ? r.uni(0.5, 0.99999) : r.uni(-5, 0.9), r.uni(-2, 2)};
      q.lo = {-1e3, -1e3, -1e3}; q.hi = {1e3, 1 - 1e-9, 1e3}; break; }
   case 6: {
      q.truth = {r.uni(0.02, 0.9), r.uni(3, 7), r.uni(0.3, 1)}; V ev; const int m = 200;
      for (int i = 0; i < m; ++i) ev.push_back(r.uni(0, 1) < q.truth[0] ? q.truth[1] + q.truth[2] * r.gaus() : r.uni(0, 10));
      q.f = [=](const V &p) { double s = 0; for (double x : ev) { const double z = (x - p[1]) / p[2]; s += std::log(p[0] * std::exp(-0.5 * z * z) / (p[2] * std::sqrt(2 * M_PI)) + (1 - p[0]) * 0.1); } return -2 * s; };
      q.start = {two ? r.uni(0.9, 1) : r.uni(0, 1), q.truth[1] + r.uni(-0.5, 0.5), q.truth[2] * r.uni(0.5, 2)};
      q.lo = {0, 0, 0.05}; q.hi = {1, 10, 10}; break; }
   case 10: q.truth = {r.uni(5, 50), r.uni(3, 7), r.uni(0.5, 1.5), r.uni(-2, 2)}; lsq(peak, 1);
      q.start = {q.truth[0] * r.uni(0.5, 2), q.truth[1] + r.uni(-0.7, 0.7), q.truth[2] * r.uni(0.5, 2), 0}; break;
   case 11: q.truth = {r.uni(-2, 2), r.uni(-2, 2), r.uni(-1, 1), r.uni(-0.1, 0.1)};
      lsq([](double x, const V &p) { return p[0] + x * (p[1] + x * (p[2] + x * p[3])); }, 1); q.start = V(4, 0.); break;
   case 12: q.truth = {r.uni(10, 60), r.uni(0.7, 3), r.uni(-2, 2)}; lsq(decay, 1);
      q.start = {q.truth[0] * r.uni(0.5, 2), q.truth[1] * r.uni(0.5, 2), 0}; break;
   case 13: { const int d = 2 + k % 4; q.truth = V(d, 1.); for (int j = 0; j < d; ++j) q.start.push_back(r.uni(-2, 2));
      q.f = [](const V &p) { double s = 0; for (size_t i = 0; i + 1 < p.size(); ++i) s += 100 * std::pow(p[i + 1] - p[i] * p[i], 2) + std::pow(1 - p[i], 2); return s; }; break; }
   default: q.truth = {r.uni(0, 3), r.uni(-0.2, 0.2)};
      for (double x : xs) ys.push_back(r.poisson(std::exp(q.truth[0] + q.truth[1] * x)));
      q.f = [=](const V &p) { double s = 0; for (size_t i = 0; i < xs.size(); ++i) { const double e = p[0] + p[1] * xs[i]; s += std::exp(e) - ys[i] * e; } return 2 * s; };
      q.start = {1, 0};
   }
   for (double x : q.start) q.step.push_back(x ? 0.01 * std::fabs(x) : 0.1); // the default of iminuit
   q.limits = family == 15;
   return q;
}
std::uint64_t hash(const V &p, double f, long calls) {
   std::uint64_t h = calls; V all = p; all.push_back(f);
   for (double x : all) { std::uint64_t b; std::memcpy(&b, &x, 8); h = (h ^ b) * 1099511628211ull; h ^= h >> 29; }
   return h;
}
int main(int argc, char **argv) {
   const int fits = argc > 1 ? std::atoi(argv[1]) : 100, strategy = argc > 2 ? std::atoi(argv[2]) : 1;
   const double outside = argc > 3 ? std::atof(argv[3]) : NAN;
   MnPrint::SetGlobalLevel(-1);
   std::printf("family\tn\tfits\tvalid\tright\tvalid_wrong\tcalls\tnonfinite_input\tundefined\tfits_with_nonfinite_input\n");
   for (int family : {0, 1, 2, 3, 4, 5, 6, 7, 10, 11, 12, 13, 14, 15}) {
      long c[8] = {};
      for (int k = 0; k < fits; ++k) {
         const Problem q = make(family, k); const int n = q.truth.size();
         auto fit = [&](const V &start, bool limits, double out, int s, double tol, Fcn &fcn) {
            fcn.f = q.f; fcn.outside = out; fcn.up = q.up; MnUserParameterState st;
            for (int j = 0; j < n; ++j) { const std::string name = "p" + std::to_string(j);
               if (limits && !q.lo.empty()) st.Add(name, std::min(std::max(start[j], q.lo[j]), q.hi[j]), q.step[j], q.lo[j], q.hi[j]); else st.Add(name, start[j], q.step[j]); }
            return MnMigrad(fcn, st, MnStrategy(s))(0, tol); };
         double best = INFINITY;
         for (const V &from : {q.truth, q.start}) { Fcn ref; const double v = q.f(fit(from, !q.lo.empty(), 1e10, 2, 1e-3, ref).UserState().Params()); if (v < best) best = v; }
         Fcn fcn; const FunctionMinimum m = fit(q.start, q.limits, outside, strategy, 0.1, fcn);
         const V p = m.UserState().Params(); const double v = q.f(p); const bool ok = v - best <= 0.01 * q.up;
         // a valid result that is not the best minimum: is it another minimum? 1 if all central slopes times the errors
         // are below 0.2 Up, which is a distance to the minimum below about 0.01 Up in each parameter
         int stays = -1;
         if (m.IsValid() && !ok) {
            stays = 1;
            const V e = m.UserState().Errors();
            for (int j = 0; j < n; ++j) { V a = p, b = p; const double h = 1e-3 * e[j]; a[j] += h; b[j] -= h; if (!(std::fabs(q.f(a) - q.f(b)) / 2 / h * e[j] < 0.2 * q.up)) stays = 0; }
         }
         c[0] += m.IsValid(); c[1] += m.IsValid() && ok; c[2] += m.IsValid() && !ok; c[3] += fcn.calls; c[4] += fcn.badInput; c[5] += fcn.undefined; c[6] += fcn.badInput > 0;
         std::fprintf(stderr, "%d %d %d %d %ld %ld %ld %016llx %.10g %.10g %d %d %s\n", family, n, k, m.IsValid() ? 1 + ok : 0, fcn.calls, fcn.undefined, fcn.badInput, (unsigned long long)hash(p, m.Fval(), fcn.calls), v, best, int(std::isfinite(q.f(q.start))), stays, fcn.first.c_str());
      }
      std::printf("%d\t0\t%d\t%ld\t%ld\t%ld\t%ld\t%ld\t%ld\t%ld\n", family, fits, c[0], c[1], c[2], c[3], c[4], c[5], c[6]);
   }
}
