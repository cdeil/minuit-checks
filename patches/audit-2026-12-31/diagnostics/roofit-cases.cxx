#include <RooFormulaVar.h>
#include <RooHelpers.h>
#include <RooMinimizer.h>
#include <RooRealVar.h>

#include <cmath>
#include <iomanip>
#include <iostream>
#include <sstream>

void InvalidEvaluations()
{
   unsigned int fits = 0, initiallyValid = 0, invalidFailures = 0, recovered = 0;
   unsigned int mixedValid = 0;
   for (unsigned int strategy : {0u, 1u, 2u})
      for (double coefficient : {0.01, 0.1, 0.2, 0.5, 1., 2., 10.})
         for (double start : {-0.75, -0.5, -0.25, 0.1, 0.25, 0.5, 0.75})
            for (double domain : {1., 2., 5., 10.}) {
               RooRealVar x("x", "x", start, -3., 3.);
               RooRealVar offset("offset", "offset", domain);
               offset.setConstant(true);
               std::ostringstream formula;
               formula << std::setprecision(17) << "sqrt(offset+(" << coefficient << ")*x*x)";
               const auto text = formula.str();
               RooFormulaVar objective("f", text.c_str(), {x, offset});
               RooMinimizer minim(objective);
               minim.setPrintLevel(-1);
               minim.setPrintEvalErrors(-1);
               minim.setStrategy(strategy);
               const auto run = [&] { return fits % 2 == 0 ? minim.migrad() : minim.minimize("Minuit2", "Migrad"); };

               const auto first = run();
               initiallyValid += first == 0;
               const auto validEvals = minim.evalCounter();
               std::cout << fits << " valid " << validEvals << ' ' << x.getVal() << ' ' << x.getError() << '\n';

               offset.setVal(-100.);
               const auto second = run();
               invalidFailures += second == -1;
               std::cout << fits << " invalid " << minim.evalCounter() - validEvals << ' ' << x.getVal() << ' '
                         << x.getError() << '\n';

               minim.zeroEvalCount();
               offset.setVal(domain);
               const auto third = run();
               recovered += third == 0;
               std::cout << fits << " recovered " << minim.evalCounter() << ' ' << x.getVal() << ' ' << x.getError()
                         << '\n';

               // This run starts within the valid domain and may then cross its boundary.
               x.setVal(start);
               offset.setVal(-0.005 * coefficient);
               const auto fourth = run();
               mixedValid += fourth == 0;
               std::cerr << "status " << fits << ' ' << first << ' ' << second << ' ' << third << ' ' << fourth << '\n';
               std::cout << fits++ << " mixed " << minim.evalCounter() << ' ' << x.getVal() << ' ' << x.getError()
                         << '\n';
            }

   std::cerr << "RooFit cases " << fits << " initially valid " << initiallyValid << " all-invalid failures "
             << invalidFailures << " recovered " << recovered << " mixed-domain fits with status 0 " << mixedValid
             << '\n';
}

int main(int argc, char **)
{
   if (argc > 1) {
      RooHelpers::LocalChangeMsgLevel messages{RooFit::FATAL};
      std::cout << std::hexfloat;
      InvalidEvaluations();
      return 0;
   }
   RooHelpers::LocalChangeMsgLevel messages{RooFit::WARNING};
   unsigned int fits = 0, migrationValid = 0, firstMatches = 0, secondMatches = 0, thirdMatches = 0;
   unsigned int minosSuccesses = 0, evaluations = 0;
   std::cout << std::hexfloat;
   for (double a : {0.1, 0.25, 0.5, 1., 2., 4., 10.})
      for (double b : {0.25, 1., 4.})
         for (double rho : {0., 0.25, 0.6})
            for (double start : {-1., 0.1, 1.3})
               for (double center : {-0.2, 0.2}) {
                  RooRealVar x("x", "x", start, -50., 50.);
                  RooRealVar y("y", "y", -start, -50., 50.);
                  x.setError(0.1);
                  y.setError(0.1);
                  std::ostringstream formula;
                  formula << std::setprecision(17);
                  const double cross = 2. * rho * std::sqrt(a * b);
                  formula << '(' << a << ")*(x-(" << center << "))^2+(" << b << ")*(y+(" << center << "))^2+("
                          << cross << ")*(x-(" << center << "))*(y+(" << center << "))";
                  const auto text = formula.str();
                  RooFormulaVar objective("f", text.c_str(), {x, y});
                  RooMinimizer minim(objective);
                  minim.setPrintLevel(-1);
                  minim.setErrorLevel(1.);
                  const auto migrad = minim.migrad();
                  migrationValid += migrad == 0;
                  unsigned int repeat = 0;
                  for (double level : {1., 4., 0.25}) {
                     minim.setErrorLevel(level);
                     const auto status = minim.minos(x);
                     minosSuccesses += status == 0;
                     const auto lower = x.getErrorLo();
                     const auto upper = x.getErrorHi();
                     const auto expected = std::sqrt(level / (a * (1. - rho * rho)));
                     const bool matches = std::abs(lower + expected) < 0.02 * expected &&
                                          std::abs(upper - expected) < 0.02 * expected;
                     firstMatches += repeat == 0 && matches;
                     secondMatches += repeat == 1 && matches;
                     thirdMatches += repeat == 2 && matches;
                     std::cout << fits << ' ' << repeat++ << ' ' << migrad << ' ' << status << ' '
                               << minim.evalCounter() << ' ' << x.getVal() << ' ' << y.getVal() << ' '
                               << x.getError() << ' ' << y.getError() << ' ' << lower << ' ' << upper << '\n';
                  }
                  evaluations += minim.evalCounter();
                  ++fits;
               }
   std::cerr << "RooFit cases " << fits << " valid MIGRAD " << migrationValid << " valid MINOS " << minosSuccesses
             << " evaluations " << evaluations << " matching analytic profile at Up=1,4,0.25 "
             << firstMatches << ' ' << secondMatches << ' ' << thirdMatches << '\n';
}
