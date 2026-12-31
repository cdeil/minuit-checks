#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMinimize.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnSimplex.h"
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <vector>

using namespace ROOT::Minuit2;

double sq(double x) { return x * x; }

struct Objective : FCNBase {
   int model = 0;
   double w = 1.;
   bool trace = false;
   mutable int evaluations = 0;
   mutable double best = std::numeric_limits<double>::infinity();
   double operator()(const std::vector<double> &p) const override
   {
      double x = p[0];
      double y = p.size() == 2 ? p[1] : 0.;
      double f = 0.;
      switch (model) {
      case 0: f = sq(sq(x)) + sq((y - 0.75 * sq(x)) / w); break;
      case 1: f = sq(x) + sq((y - std::sin(1.7 * x)) / w); break;
      case 2: f = -std::expm1(-0.15 * (sq(x) + sq(y / w))) + 1.e-7 * (sq(x) + sq(y)); break;
      case 3: f = sq(x) * (sq(x - 2.) + 0.015); break;
      case 4: f = std::abs(x) + std::abs(y - std::abs(x)) / w; break;
      }
      ++evaluations;
      best = std::min(best, f);
      if (trace)
         std::cerr << std::setprecision(17) << evaluations << ',' << x << ',' << y << ',' << f << '\n';
      return f;
   }
   double Up() const override { return 1.; }
};

void run(int api, int model, double w, double x, double y, double dx, double dy, unsigned budget, double tol,
         bool trace = false)
{
   Objective objective;
   objective.model = model;
   objective.w = w;
   objective.trace = trace;
   MnUserParameters p;
   p.Add("x", x, dx);
   if (model != 3)
      p.Add("y", y, dy);
   auto m = api == 0 ? MnSimplex(objective, p)(budget, tol) : MnMinimize(objective, p)(budget, tol);
   const auto state = m.UserState();
   std::cout << api << ',' << model << ',' << w << ',' << x << ',' << y << ',' << dx << ',' << dy << ',' << budget << ','
             << tol << ',' << m.IsValid() << ',' << m.HasReachedCallLimit() << ',' << m.Fval() << ',' << m.Edm() << ','
             << m.NFcn() << ',' << objective.evaluations << ',' << objective.best << ',' << state.Value(0) << ','
             << (model == 3 ? 0. : state.Value(1)) << '\n';
}

int main(int argc, char **argv)
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   if (argc == 10) {
      run(std::atoi(argv[1]), std::atoi(argv[2]), std::atof(argv[3]), std::atof(argv[4]), std::atof(argv[5]),
          std::atof(argv[6]), std::atof(argv[7]), std::atoi(argv[8]), std::atof(argv[9]), true);
      return 0;
   }
   for (int api : {0, 1})
      for (int model : {0, 1, 2, 3, 4})
         for (double width : {0.003, 0.03, 0.3, 1.}) {
            if (model == 3 && width != 1.)
               continue;
            for (double x : {-3., -2., -1.5, -1., -0.5, 0., 0.5, 1., 1.5, 2., 3.})
               for (double y : {-3., -2., -1.5, -1., -0.5, 0., 0.5, 1., 1.5, 2., 3.}) {
                  if (model == 3 && y != 0.)
                     continue;
                  for (double step : {0.125, 0.5, 1., 2., 4.})
                     for (unsigned budget : {8u, 24u, 64u, 256u, 1000u})
                        for (double tolerance : {1.e-4, 1.e-8})
                           run(api, model, width, x, y, step, step, budget, tolerance);
               }
         }
}
