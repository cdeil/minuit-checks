#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

struct Objective final : FCNBase {
   std::string name;
   mutable std::vector<std::vector<double>> calls;
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &p) const override
   {
      calls.push_back(p);
      double result = 0;
      if (name == "quad4") {
         for (double x : p)
            result += x * x;
      } else {
         for (std::size_t i = 1; i < p.size(); ++i) {
            const double x = p[i - 1], a = p[i] - x * x, b = 1 - x;
            result += 100 * a * a + b * b;
         }
      }
      return result;
   }
};

std::vector<double> parse(const std::string &text)
{
   std::istringstream input(text);
   std::vector<double> result;
   for (std::string value; std::getline(input, value, ',');)
      result.push_back(std::stod(value));
   return result;
}

int main(int argc, char **argv)
{
   if (argc != 2)
      return 2;
   std::ifstream input(argv[1]);
   if (!input)
      return 2;
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17) << std::boolalpha;
   Objective objective;
   unsigned strategy, maxcalls;
   double tol;
   std::string start, errors;
   while (input >> objective.name >> strategy >> tol >> maxcalls >> start >> errors) {
      objective.calls.clear();
      const MnUserParameterState state(parse(start), parse(errors));
      const auto m = MnMigrad(objective, state, MnStrategy(strategy))(maxcalls, tol);
      std::cout << "RESULT\troot\t" << objective.name << '\t' << m.IsValid() << '\t'
                << m.Fval() << '\t' << m.Edm() << '\t' << m.NFcn() << '\t' << objective.calls.size();
      for (double x : m.UserState().Params())
         std::cout << '\t' << x;
      std::cout << '\n';
      for (std::size_t i = 0; i < objective.calls.size(); ++i) {
         std::cout << "FCN\troot\t" << objective.name << '\t' << i;
         for (double x : objective.calls[i])
            std::cout << '\t' << x;
         std::cout << '\n';
      }
   }
}
