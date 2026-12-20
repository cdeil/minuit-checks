#include "Axis.h"

#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnUserParameterState.h>
#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

struct Trial {
   double sign, width, target, sigma, start, step, coupling, quartic;
   int dim;
   bool analytical;
};

struct BadPoint {};

struct Objective : FCNBase {
   const Trial &t;
   const Axis &a;
   mutable int evaluations = 0;

   explicit Objective(const Trial &trial, const Axis &axis) : t(trial), a(axis) {}

   Axis::Sample sample(double u) const { return a.kind == Mode::Root ? Axis::Sample{u, 1.} : a(u); }

   double Up() const override { return 1.; }

   double cost(double x, double y) const
   {
      const double z = (t.sign * x - t.target) / t.sigma;
      const double r = t.dim == 2 ? y - t.coupling * z : 0.;
      return z * z + r * r + t.quartic * z * z * z * z;
   }

   double operator()(const std::vector<double> &p) const override
   {
      ++evaluations;
      const auto x = sample(p[0]);
      if (!std::isfinite(x.value) || (p.size() > 1 && !std::isfinite(p[1]))) {
         std::cerr << "nonfinite trial " << x.value << " " << t.width << " " << t.start << '\n';
         throw BadPoint{};
      }
      if (!(x.value >= a.lo && x.value <= a.hi))
         throw std::runtime_error("infeasible trial");
      return cost(x.value, t.dim == 2 ? p[1] : 0.);
   }

   bool HasGradient() const override { return t.analytical; }

   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      const auto x = sample(p[0]);
      const double z = (t.sign * x.value - t.target) / t.sigma;
      const double r = p.size() > 1 ? p[1] - t.coupling * z : 0.;
      const double g = 2. * t.sign * (z - t.coupling * r + 2. * t.quartic * z * z * z) / t.sigma;
      if (p.size() == 1)
         return {g * x.derivative};
      return {g * x.derivative, 2. * r};
   }
};

struct Policy {
   Mode mode;
   bool reanchor, inward, rescue;
};

struct Result {
   double x, y, cost, ratio;
   bool valid, accurate;
   int calls;
};

Result solve(Mode mode, const Trial &t, double start, double y, unsigned budget)
{
   const double lo = t.sign > 0. ? 0. : -t.width;
   const double hi = t.sign > 0. ? t.width : 0.;
   const Axis axis(lo, hi, start, t.step, mode);
   const Objective f(t, axis);
   MnUserParameterState state;
   if (mode == Mode::Root) {
      state.Add("x", start, t.step, lo, hi);
   } else {
      const double up = axis.inverse(std::min(start + t.step, hi));
      const double down = axis.inverse(std::max(start - t.step, lo));
      const double u = axis.inverse(start);
      // The physical step can be smaller than one representable change in x.
      const double du = up != down ? 0.5 * std::abs(up - down) : t.step / std::abs(axis(u).derivative);
      if (!(std::isfinite(du) && du > 0.))
         throw std::runtime_error("invalid step");
      state.Add("u", u, du);
   }
   if (t.dim == 2)
      state.Add("y", y, 0.1);
   try {
      const auto m = MnMigrad(f, state)(budget);
      const auto &h = m.UserState();
      const auto x = f.sample(h.Value(0));
      const double ratio = h.HasCovariance() ? std::abs(x.derivative) * std::sqrt(h.Covariance()(0, 0)) / t.sigma
                                             : std::numeric_limits<double>::quiet_NaN();
      return {x.value,     t.dim == 2 ? h.Value(1) : 0., m.Fval(),     ratio,
              m.IsValid(), m.HasAccurateCovar(),         f.evaluations};
   } catch (const BadPoint &) {
      const auto nan = std::numeric_limits<double>::quiet_NaN();
      return {nan, nan, nan, nan, false, false, f.evaluations};
   }
}

void fit(Policy policy, const Trial &t, const std::string &group)
{
   const auto mode = policy.mode;
   const double start = t.sign * t.start;
   const double lo = t.sign > 0. ? 0. : -t.width;
   const double hi = t.sign > 0. ? t.width : 0.;
   constexpr int budget = 1000;
   Result best = solve(mode, t, start, 1., budget);
   int calls = best.calls;
   const auto restart = [&](double x) {
      if (calls + 20 >= budget)
         return;
      const auto alt = solve(mode, t, x, best.y, budget - calls);
      calls += alt.calls;
      if (alt.cost < best.cost || (alt.valid && !best.valid && alt.cost <= best.cost + 1.e-6))
         best = alt;
   };
   const Axis identity(lo, hi, start, t.step, Mode::Root);
   const Objective physical(t, identity);
   const auto probe = [&](double x) {
      ++calls;
      return physical.cost(x, best.y);
   };
   const bool crossed = (hi - start < start - lo) != (hi - best.x < best.x - lo);
   if (policy.reanchor && crossed && t.width * 1.e-6 > t.step && best.x >= lo && best.x <= hi)
      restart(best.x);

   if (policy.rescue && (!best.valid || !best.accurate) && std::isfinite(best.x)) {
      // If the matrix is unreliable, check for descent in physical units.
      // Keep the nuisance parameter fixed for this diagnostic line search.
      double selected = best.x;
      double minimum = best.cost;
      for (double direction : {-1., 1.}) {
         double distance = std::max(t.step, 1.e-7 * std::abs(best.x));
         for (int j = 0; j < 32 && calls + 20 < budget; ++j) {
            const double trial = std::clamp(best.x + direction * distance, lo, hi);
            if (trial == best.x)
               break;
            const double value = probe(trial);
            if (!(value < minimum))
               break;
            selected = trial;
            minimum = value;
            if (trial == lo || trial == hi)
               break;
            distance *= 4.;
         }
      }
      if (minimum < best.cost - 1.e-6) {
         restart(selected);
         if (best.cost > minimum + 1.e-6)
            best.valid = false;
      }
   }

   if (policy.inward && std::min(best.x - lo, hi - best.x) < t.step) {
      const double direction = best.x - lo < hi - best.x ? 1. : -1.;
      for (double fraction : {1., 0.1, 0.01, 0.001}) {
         if (calls >= budget)
            break;
         const double trial = std::clamp(best.x + direction * fraction * t.step, lo, hi);
         const double value = probe(trial);
         if (value < best.cost - 1.e-8) {
            restart(trial);
            if (best.cost > value + 1.e-6)
               best.valid = false;
            break;
         }
      }
   }
   const double z0 = std::min(t.target, 0.) / t.sigma;
   // Score the returned parameters, independently of the minimum reported by MIGRAD.
   const double excess = physical.cost(best.x, best.y) - (z0 * z0 + t.quartic * z0 * z0 * z0 * z0);
   std::cout << group << ' ' << t.analytical << ' ' << t.dim << ' ' << t.width << ' ' << t.sign << ' ' << t.target
             << ' ' << t.sigma << ' ' << t.start << ' ' << t.step << ' ' << t.coupling << ' ' << t.quartic << ' '
             << best.x * t.sign << ' ' << excess << ' ' << best.valid << ' ' << best.accurate << ' ' << best.ratio
             << ' ' << calls << '\n';
}

int main(int argc, char **argv)
{
   if (argc < 2)
      return 2;
   const std::string method(argv[1]);
   const std::string checks = argc > 2 ? argv[2] : "none";
   if (checks != "none" && checks != "restart" && checks != "inward" && checks != "all")
      throw std::invalid_argument("unknown check");
   const Mode mode = method == "root"     ? Mode::Root
                     : method == "angle"  ? Mode::Angle
                     : method == "scaled" ? Mode::Scaled
                     : method == "cubic"  ? Mode::Cubic
                                          : throw std::invalid_argument("unknown mode");
   const Policy policy{mode, checks != "none", checks == "inward" || checks == "all", checks == "all"};
   std::cout << std::setprecision(10)
             << "group gradient dim width sign target sigma start step coupling quartic x excess valid accurate "
                "ratio calls\n";
   for (bool analytical : {false, true})
      for (int dim : {1, 2})
         for (double width : {4., 1.e6, 1.e9, 1.e12, 1.e14, 1.e16})
            for (double sign : {1., -1.})
               for (double target : {-1., 0., 0.05, 1.5})
                  for (double sigma : {0.1, 1.})
                     for (double start : {0., 1.e-12, 0.3, 1.5, 3.})
                        fit(policy, {sign, width, target, sigma, start, 0.1 * sigma, 2., 0., dim, analytical},
                            "grid");

   // Paired near and opposite starts, repeated with an independent seed.
   for (bool validation : {false, true}) {
      std::mt19937_64 rng(validation ? 24708 : 24707);
      const auto draw = [&]() { return std::ldexp(static_cast<double>(rng() >> 11), -53); };
      for (int i = 0; i < (validation ? 5000 : 1500); ++i) {
         const double sign = draw() < 0.5 ? -1. : 1.;
         const double width = std::pow(10., 2. + 14. * draw());
         const double sigma = std::pow(10., 2. * draw() - 2.);
         const double target = (draw() - 0.2) * 3.;
         const double start = draw() < 0.2 ? 0. : std::pow(10., 14. * draw() - 13.);
         const double step = sigma * std::pow(10., 3. * draw() - 2.);
         const double coupling = 8. * draw() - 4.;
         const double quartic = draw() < 0.5 ? 0. : 0.1;
         Trial trial{sign, width, target, sigma, start, step, coupling, quartic, draw() < 0.5 ? 1 : 2, draw() < 0.5};
         fit(policy, trial, validation ? "near2" : "near");
         trial.start = width * (0.55 + 0.45 * draw());
         fit(policy, trial, validation ? "opposite2" : "opposite");
      }
   }

   // Ordinary interior fits in a box of fixed width. No near-edge target.
   std::mt19937_64 rng(24709);
   const auto draw = [&]() { return std::ldexp(static_cast<double>(rng() >> 11), -53); };
   for (int i = 0; i < 1000; ++i) {
      const double sign = draw() < 0.5 ? -1. : 1.;
      const double sigma = std::pow(10., 2. * draw() - 3.);
      const double target = 0.1 + 0.8 * draw();
      const double start = 0.1 + 0.8 * draw();
      const double step = std::min(0.5, sigma * std::pow(10., 3. * draw() - 2.));
      fit(policy,
          {sign, 1., target, sigma, start, step, 8. * draw() - 4., draw() < 0.5 ? 0. : 0.1, draw() < 0.5 ? 1 : 2,
           draw() < 0.5},
          "interior");
   }
}
