#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"

#include <cmath>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>

using namespace ROOT::Minuit2;

struct Bowl : FCNBase {
   double offset = 0.;
   bool analytic = false;
   mutable unsigned calls = 0;
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      double result = offset;
      for (unsigned i = 0; i < p.size(); ++i)
         result += (i + 1) * p[i] * p[i];
      return result;
   }
   bool HasGradient() const override { return analytic; }
   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      std::vector<double> g;
      for (unsigned i = 0; i < p.size(); ++i)
         g.push_back(2 * (i + 1) * p[i]);
      return g;
   }
};

int main()
{
   std::cout << std::setprecision(17);
   for (int level : {1, 3}) {
      MnPrint::SetGlobalLevel(level);
      for (unsigned sample = 0; sample < 300; ++sample) {
         Bowl f;
         f.analytic = sample % 2;
         f.offset = std::pow(10., double(sample % 23) / 2);
         MnUserParameterState state;
         if (f.analytic) {
            for (auto name : {"x", "y", "z"})
               state.Add(name, 0.06 * double(sample % 20), 0.1);
         } else {
            state.Add("x", 0., 0.001);
            state.SetLowerLimit(0, 0.);
         }
         const unsigned limit = sample % 9 == 0 ? 4 : 0;
         std::ostringstream capture;
         auto *old = std::cerr.rdbuf(capture.rdbuf());
         auto min = MnMigrad(f, state, MnStrategy{f.analytic ? 1u : 0u})(limit);
         if (f.analytic && min.IsValid())
            MnHesse{}(f, min);
         std::cerr.rdbuf(old);
         const auto logs = capture.str();
         std::cout << level << ' ' << sample << ' ' << f.analytic << ' ' << limit << ' ' << min.IsValid() << ' '
                   << min.Fval() << ' ' << min.Edm() << ' ' << min.NFcn() << ' ' << f.calls << ' '
                   << (logs.find("Analytical calculator") != std::string::npos) << ' '
                   << (logs.find("No improvement in line search") != std::string::npos) << ' '
                   << (logs.find("reached function call limit") != std::string::npos) << '\n';
      }
   }
}
