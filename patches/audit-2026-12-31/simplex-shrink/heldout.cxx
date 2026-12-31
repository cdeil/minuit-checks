#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMinimize.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnSimplex.h"
#include "Minuit2/MnUserParameters.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

// All objectives are nonnegative on their parameter domain and have value zero at center.
constexpr const char *names[] = {"square", "sine", "kink", "needle", "huber", "two-well",
                                 "ripple", "boundary", "quartic-valley"};

double uniform(std::uint32_t &state)
{
   state = 1664525u * state + 1013904223u;
   return double(state >> 8) / 16777216.;
}

double sq(double x) { return x * x; }
double huber(double x) { return std::abs(x) > 1. ? 2. * std::abs(x) - 1. : sq(x); }

struct HeldOut : FCNBase {
   int model;
   int dimension;
   int trial;
   double width;
   double orientation;
   bool bounded;
   bool trace;
   std::vector<double> center;
   mutable int calls = 0;
   mutable double best = std::numeric_limits<double>::infinity();

   HeldOut(int model_, int n, int trial_, bool trace_)
      : model(model_), dimension(n), trial(trial_), width(std::array{1., 0.1, 0.01, 0.001}[trial % 4]),
        orientation(std::array{0., 0.41, -0.83}[trial % 3]), bounded(model == 7 || trial % 5 == 4), trace(trace_),
        center(n)
   {
      for (int i = 0; i < dimension; ++i)
         if (trial % 4 >= 2)
            center[i] = i % 2 == 0 ? 131. : -97.;
   }

   double value(const std::vector<double> &x) const
   {
      auto z = [&](int i) { return x[i] - center[i]; };
      double c = std::cos(orientation);
      double s = std::sin(orientation);
      double result = 0.;
      for (int i = 0; i < dimension; i += 2) {
         double u = z(i);
         double v = i + 1 < dimension ? z(i + 1) : 0.;
         if (i + 1 < dimension && (model != 7 || i > 0)) {
            double a = c * u - s * v;
            v = s * u + c * v;
            u = a;
         }
         double weight = 1. / (1. + 0.125 * i);
         switch (model) {
         case 0:
            result += weight * (sq(u) + sq(v / width));
            break;
         case 1:
            result += weight * (sq(u) + (i + 1 < dimension ? sq((v - std::sin(1.7 * u)) / width) : 0.));
            break;
         case 2:
            result += weight * (std::abs(u) + (i + 1 < dimension ? std::abs(v - std::abs(u)) / width : 0.));
            break;
         case 3:
            result += weight * -std::expm1(-0.15 * (sq(u) + sq(v / width))) + 1.e-7 * weight * (sq(u) + sq(v));
            break;
         case 4:
            result += weight * (huber(u) + huber(v / width));
            break;
         case 5: {
            double global = sq(u) + sq(v / width);
            double local = sq(u - 2.) + sq(v / width) + 0.015;
            result += weight * global * local;
            break;
         }
         case 6:
            result += weight * (sq(u) + 2. * (1. - std::cos(7. * u)) + sq(v / width));
            break;
         case 7:
            result += weight * (sq(u) + sq(v / width));
            if (i == 0)
               result += u;
            break;
         case 8:
            result += weight * (sq(sq(u)) + (i + 1 < dimension ? sq((v - 0.75 * sq(u)) / width) : 0.));
            break;
         }
      }
      return result;
   }

   double operator()(const std::vector<double> &x) const override
   {
      double result = value(x);
      ++calls;
      best = std::min(best, result);
      if (trace) {
         std::cerr << std::setprecision(17) << "evaluation " << calls << " f " << result << " x";
         for (double v : x)
            std::cerr << ' ' << v;
         std::cerr << '\n';
      }
      return result;
   }

   double Up() const override { return 1.; }

   MnUserParameters parameters() const
   {
      MnUserParameters pars;
      std::uint32_t random = 0x4ab22092u + trial * 613u + dimension * 911u;
      double typicalStep = std::array{0.03, 0.4, 1.2, 3.5, 6.}[trial % 5];
      for (int i = 0; i < dimension; ++i) {
         double initial = center[i] + 8. * (uniform(random) - 0.5);
         double step = typicalStep * (0.6 + 0.8 * uniform(random));
         if (model == 7 && i == 0)
            initial = center[i] + std::abs(initial - center[i]);
         std::string name = "x" + std::to_string(i);
         if (bounded)
            pars.Add(name, initial, step, center[i] - (model == 7 && i == 0 ? 0. : 4.), center[i] + 4.);
         else
            pars.Add(name, initial, step);
      }
      return pars;
   }
};

void run(int api, int model, int dimension, int trial, int budget, double tolerance, bool trace)
{
   HeldOut fcn(model, dimension, trial, trace);
   auto pars = fcn.parameters();
   auto minimum = api == 0 ? MnSimplex(fcn, pars)(budget, tolerance) : MnMinimize(fcn, pars)(budget, tolerance);
   auto fitted = minimum.UserState().Params();
   double error = 0.;
   for (int i = 0; i < dimension; ++i)
      error = std::max(error, std::abs(fitted[i] - fcn.center[i]));
   std::cout << (api ? "combined" : "simplex") << ',' << names[model] << ',' << dimension << ',' << trial << ','
             << budget << ',' << tolerance << ',' << minimum.IsValid() << ',' << minimum.IsAboveMaxEdm() << ','
             << minimum.HasReachedCallLimit() << ',' << fcn.calls << ',' << minimum.NFcn() << ',' << minimum.Fval()
             << ',' << fcn.value(fitted) << ',' << fcn.best << ',' << minimum.Edm() << ',' << error << '\n';
}

int main(int argc, char **argv)
{
   const bool trace = argc == 7;
   MnPrint::SetGlobalLevel(trace ? 3 : -1);
   std::cout << std::setprecision(17)
             << "api,model,n,trial,budget,tol,valid,above,limit,real,reported,fval,direct,best,edm,error\n";
   if (argc == 7 || (argc == 8 && std::string(argv[7]) == "--quiet")) {
      run(std::atoi(argv[1]), std::atoi(argv[2]), std::atoi(argv[3]), std::atoi(argv[4]), std::atoi(argv[5]),
          std::atof(argv[6]), trace);
      return 0;
   }
   for (int api : {0, 1})
      for (int n : {1, 2, 3, 5, 10, 30, 100})
         for (int model = 0; model < 9; ++model)
            for (int trial = 0; trial < (n <= 5 ? 100 : n <= 10 ? 50 : 12); ++trial)
               for (int budget : {2, 8, 24, 64, 256, 2000})
                  for (double tolerance : {1.e-4, 1.e-8})
                     run(api, model, n, trial, budget, tolerance, false);
}
