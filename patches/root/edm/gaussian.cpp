#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"

#include <iomanip>
#include <iostream>

using namespace ROOT::Minuit2;

struct Gaussian final : FCNBase {
   double goal, sigma, offset;
   double operator()(const std::vector<double> &p) const override
   {
      const double z = p[0] - goal;
      return (z * z - offset) / (2 * sigma * sigma);
   }
   double Up() const override { return 0.5; }
};

int main()
{
   double start, step;
   int shifted;
   unsigned int strategy;
   Gaussian f;
   std::cout << std::setprecision(17);
   while (std::cin >> strategy >> start >> step >> f.goal >> f.sigma >> shifted) {
      f.offset = shifted ? (start - f.goal) * (start - f.goal) : 0.;
      MnUserParameters p;
      p.Add("mu", start, step, -3., 3.);
      const auto m = MnMigrad(f, p, MnStrategy{strategy})(305, 0.1);
      const auto &s = m.UserState();
      std::cout << "fit " << s.Value(0) << ' ' << s.Error(0) << ' ' << m.IsValid() << ' ' << m.Edm()
                << ' ' << m.NFcn() << '\n';
   }
}
