// Realistic fits with an undefined region, and ordinary fits as a control.
//
// Adapted from contributions/migrad-nan-guard/edges.cxx of minuit-checks.
// usage: edges-simplex <simplex|combo> <fits per family> <nan|inf|-inf> [time]   one line per fit on stdout
//
// simplex: MnSimplex alone. combo: MIGRAD, and while it is not valid SIMPLEX and MIGRAD with strategy 2, up to four
// times, as Minuit.migrad() of iminuit does.
// Families 0-6 and 10-15 as in edges.cxx (0-6 have an edge, 10-15 are never undefined). 7 starts outside.
// New: 20 correlated parabola of 2-5 parameters with one or two walls near the minimum, 21 with holes, both with the
// minimum 0 at a known point and large start steps. 22 = 20 without walls and 23 = 21 without holes, as a control.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnSimplex.h"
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
#include <chrono>
#include <stdexcept>
using namespace ROOT::Minuit2;
using V = std::vector<double>;
struct Fcn : FCNBase {
   std::function<double(const V &)> f;
   double outside = NAN, up = 1;
   mutable std::uint64_t path = 14695981039346656037ull; // hash of all calls
   mutable long calls = 0, badInput = 0, undefined = 0;
   double Up() const override { return up; }
   double operator()(const V &p) const override {
      if (++calls > 200000) throw std::runtime_error("call cap");
      for (double x : p) { std::uint64_t b; std::memcpy(&b, &x, 8); path = (path ^ b) * 1099511628211ull; path ^= path >> 29; }
      if (std::any_of(p.begin(), p.end(), [](double x) { return !std::isfinite(x); }) && true) ++badInput;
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
   case 20: case 21: case 22: case 23: {
      const int d = 2 + k % 4; for (int j = 0; j < d; ++j) { q.truth.push_back(r.uni(-3, 3)); }
      V a(d * d); for (double &x : a) x = r.gaus();
      std::vector<V> walls, holes; // distances in units of the width of a parameter
      const int nw = g % 2 ? 0 : 1 + int(r.uni(0, 2)), nh = g % 2 ? 1 + int(r.uni(0, 6)) : 0;
      for (int w = 0; w < nw; ++w) { V u(d + 1); double l = 0; for (int j = 0; j < d; ++j) { u[j] = r.gaus(); l += u[j] * u[j]; } for (int j = 0; j < d; ++j) u[j] /= std::sqrt(l); u[d] = r.uni(0.01, 2); walls.push_back(u); }
      for (int h = 0; h < nh; ++h) { V c(d + 1); double l = 0; for (int j = 0; j < d; ++j) { c[j] = r.uni(-6, 6); l += c[j] * c[j]; } c[d] = std::min(r.uni(0.2, 3), 0.9 * std::sqrt(l)); holes.push_back(c); }
      const V t = q.truth; const bool on = g < 22;
      auto inside = [=](const V &p) {
         for (const V &u : walls) { double z = 0; for (int j = 0; j < d; ++j) z += u[j] * (p[j] - t[j]); if (!(z < u[d])) return false; }
         for (const V &c : holes) { double z = 0; for (int j = 0; j < d; ++j) z += std::pow(p[j] - t[j] - c[j], 2); if (!(z > c[d] * c[d])) return false; }
         return true; };
      q.f = [=](const V &p) { if (on && !inside(p)) return double(NAN); double s = 0; for (int i = 0; i < d; ++i) { double z = p[i] - t[i]; s += z * z; double y = 0; for (int j = 0; j < d; ++j) y += a[i * d + j] * (p[j] - t[j]); s += y * y; } return s; };
      do { q.start.clear(); for (int j = 0; j < d; ++j) q.start.push_back(t[j] + r.uni(-8, 8)); } while (!inside(q.start));
      q.step.clear(); for (int j = 0; j < d; ++j) q.step.push_back(std::exp(r.uni(std::log(0.01), std::log(3))));
      return q; }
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
   if (argc < 4) return 2;
   const bool combo = std::string(argv[1]) == "combo", timing = argc > 4; const int fits = std::atoi(argv[2]);
   const double outside = std::atof(argv[3]);
   MnPrint::SetGlobalLevel(-1);
   for (int family : {0, 1, 2, 3, 4, 5, 6, 7, 20, 21, 10, 11, 12, 13, 14, 15, 22, 23}) {
      std::vector<Problem> qs; for (int k = 0; k < fits; ++k) qs.push_back(make(family, k));
      auto state = [](const Problem &q, const V &start, bool limits) { MnUserParameterState st;
         for (size_t j = 0; j < start.size(); ++j) { const std::string name = "p" + std::to_string(j);
            if (limits && !q.lo.empty()) st.Add(name, std::min(std::max(start[j], q.lo[j]), q.hi[j]), q.step[j], q.lo[j], q.hi[j]); else st.Add(name, start[j], q.step[j]); }
         return st; };
      auto fit = [&](const Problem &q, Fcn &fcn, int &rounds) {
         const MnUserParameterState st = state(q, q.start, q.limits);
         if (!combo) return MnSimplex(fcn, st, MnStrategy(1))(0, 0.1);
         FunctionMinimum m = MnMigrad(fcn, st, MnStrategy(1))(0, 0.1);
         for (rounds = 0; rounds < 4 && !m.IsValid() && !m.HasReachedCallLimit(); ++rounds) {
            m = MnSimplex(fcn, m.UserState(), MnStrategy(2))(0, 0.1);
            m = MnMigrad(fcn, m.UserState(), MnStrategy(2))(0, 0.1); }
         return m; };
      if (timing) {
         double t[7]; for (double &x : t) { int r = 0; const auto a = std::chrono::steady_clock::now();
            for (const Problem &q : qs) { Fcn f; f.f = q.f; f.outside = outside; try { fit(q, f, r); } catch (const std::runtime_error &) {} }
            x = std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - a).count() / fits; }
         std::sort(t, t + 7); std::printf("%d %.2f %.2f\n", family, t[0], t[3]); continue; }
      for (int k = 0; k < fits; ++k) {
         const Problem &q = qs[k]; double best = family >= 20 ? 0. : INFINITY;
         if (family < 20) for (const V &from : {q.truth, q.start}) { Fcn ref; ref.f = q.f; ref.outside = 1e10; const double v = q.f(MnMigrad(ref, state(q, from, !q.lo.empty()), MnStrategy(2))(0, 1e-3).UserState().Params()); if (v < best) best = v; }
         Fcn fcn; fcn.f = q.f; fcn.outside = outside; int rounds = 0;
         try {
            const FunctionMinimum m = fit(q, fcn, rounds); V p = m.UserState().Params(); const double v = q.f(p);
            int badErrors = 0; const V e = m.UserState().Errors(); for (double x : e) badErrors += !std::isfinite(x);
            V all = p; all.insert(all.end(), e.begin(), e.end()); all.push_back(m.Edm());
            // family k valid above best, calls undefined nonfinite, rounds, errors that are not finite, hash, call limit
            std::printf("%d %d %d %.10g %ld %ld %ld %d %d %016llx %d\n", family, k, m.IsValid(), v - best, fcn.calls, fcn.undefined, fcn.badInput, rounds, badErrors, (unsigned long long)(hash(all, m.Fval(), fcn.calls) ^ fcn.path), m.HasReachedCallLimit());
         } catch (const std::runtime_error &) { std::printf("%d %d -1 nan %ld %ld %ld %d 0 0 1\n", family, k, fcn.calls, fcn.undefined, fcn.badInput, rounds); }
      }
   }
}
