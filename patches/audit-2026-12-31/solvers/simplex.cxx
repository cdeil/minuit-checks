#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnPrint.h>
#include <Minuit2/MnSimplex.h>

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <iomanip>
#include <iostream>
#include <random>
#include <string>
#include <utility>
#include <vector>

using namespace ROOT::Minuit2;

namespace {

class Quadratic : public FCNBase {
public:
   Quadratic(std::vector<double> center, std::vector<double> widths, double correlation, double up = 1.)
      : center(std::move(center)), widths(std::move(widths)), correlation(correlation), up(up)
   {
   }

   double operator()(const std::vector<double> &x) const override
   {
      ++calls;
      double result = 0.;
      for (std::size_t i = 0; i < x.size(); ++i) {
         const double r = (x[i] - center[i]) / widths[i];
         result += r * r;
         if (i > 0)
            result += 2. * correlation * r * (x[i - 1] - center[i - 1]) / widths[i - 1];
      }
      return up * result;
   }

   double Up() const override { return up; }
   mutable unsigned int calls = 0;

private:
   std::vector<double> center;
   std::vector<double> widths;
   double correlation;
   double up;
};

void Historical()
{
   std::mt19937 rng(3);
   std::uniform_real_distribution<double> sample(-1., 1.);
   for (double correlation : {0., 0.45}) {
      for (const unsigned int n : {1, 2, 3, 5, 10}) {
         unsigned int valid = 0, high = 0, veryHigh = 0, calls = 0;
         double worst = 0., spread = 0.;
         for (unsigned int sampleId = 0; sampleId < 400; ++sampleId) {
            std::vector<double> center(n), widths(n);
            MnUserParameterState state;
            for (unsigned int i = 0; i < n; ++i) {
               center[i] = sample(rng);
               widths[i] = 0.5 + 0.4 * sample(rng);
               state.Add("p" + std::to_string(i), center[i] + 2. * sample(rng), 0.5);
            }
            Quadratic objective(center, widths, correlation);
            const auto result = MnSimplex(objective, state)();
            calls += objective.calls;
            if (result.IsValid()) {
               ++valid;
               high += result.Fval() > 0.1;
               veryHigh += result.Fval() > 1.;
               if (result.Fval() > worst) {
                  worst = result.Fval();
                  spread = result.Edm();
               }
            }
         }
         std::cout << "historical rho=" << correlation << " n=" << n << " valid=" << valid
                   << " gap>0.1=" << high << " gap>1=" << veryHigh << " worst=" << worst << " spread=" << spread
                   << " mean calls=" << calls / 400 << '\n';
      }
   }
}

void Independent()
{
   for (unsigned int n : {2, 5, 10}) {
      for (double tolerance : {0.1, 0.01, 0.001}) {
         for (unsigned int mode = 0; mode < 3; ++mode) {
            std::mt19937 rng(2341 + n);
            const auto random = [&] { return double(rng()) / double(rng.max()); };
            unsigned int valid = 0, high = 0, reachedLimit = 0, polished = 0;
            double worst = 0.;
            for (unsigned int sampleId = 0; sampleId < 400; ++sampleId) {
               std::vector<double> center(n), widths(n);
               MnUserParameterState state;
               for (unsigned int i = 0; i < n; ++i) {
                  center[i] = 2. * random() - 1.;
                  widths[i] = std::pow(10., random() - 0.5);
                  const double start = center[i] + widths[i] * (6. * random() - 3.);
                  const double error = mode == 0 ? 0.5 : (mode == 1 ? 0.5 : 0.01) * widths[i];
                  state.Add("p" + std::to_string(i), start, error);
               }
               Quadratic objective(center, widths, sampleId % 2 ? 0.45 : 0.);
               const auto result = MnSimplex(objective, state)(5000, tolerance);
               reachedLimit += result.HasReachedCallLimit();
               if (result.IsValid()) {
                  ++valid;
                  high += result.Fval() > 1.;
                  worst = std::max(worst, result.Fval());
                  const auto refined = MnMigrad(objective, result.UserState())();
                  polished += refined.IsValid() && refined.Fval() < 0.01;
               }
            }
            std::cout << "independent n=" << n << " tol=" << tolerance << " mode=" << mode << " valid=" << valid
                      << " gap>1=" << high << " limit=" << reachedLimit << " polished=" << polished
                      << " worst=" << worst << '\n';
         }
      }
   }
}

void Small()
{
   for (double up : {0x1p-30, 0x1p-15, 1., 0x1p15}) {
      for (double error : {0.0001, 0.5}) {
         MnUserParameterState state;
         state.Add("x", 0., error);
         state.Add("y", 0., error);
         Quadratic objective({3., 3.}, {1., 1.}, 0., up);
         const auto result = MnSimplex(objective, state)();
         std::cout << "small up=" << up << " step=" << error << " valid=" << result.IsValid()
                   << " gap/up=" << result.Fval() / up << " spread/up=" << result.Edm() / up
                   << " calls=" << objective.calls << '\n';
      }
   }
}

class Plateau : public FCNBase {
public:
   explicit Plateau(bool rounded) : rounded(rounded) {}
   double operator()(const std::vector<double> &x) const override
   {
      ++calls;
      double value = 0.;
      for (double p : x) {
         nonfinite += !std::isfinite(p);
         value += p * p;
      }
      return rounded && std::isfinite(value) ? std::floor(value) : 3.;
   }

   double Up() const override { return 1.; }
   mutable unsigned int calls = 0, nonfinite = 0;
private:
   bool rounded;
};

void Flat()
{
   for (unsigned int n : {1, 2, 5})
      for (bool rounded : {false, true})
         for (double limit : {0., 0.8})
            for (double precision : {0., 1.e-7}) {
               Plateau objective(rounded);
               MnUserParameterState state;
               for (unsigned int i = 0; i < n; ++i) {
                  const auto name = "p" + std::to_string(i);
                  if (limit == 0.)
                     state.Add(name, 0., 0.1);
                  else
                     state.Add(name, 0., 0.1, -limit, limit);
               }
               if (precision > 0.)
                  state.SetPrecision(precision);
               const auto result = MnSimplex(objective, state)();
               std::cout << "flat n=" << n << " rounded=" << rounded << " limit=" << limit << " precision=" << precision
                         << " valid=" << result.IsValid() << " nonfinite coordinates=" << objective.nonfinite
                         << " calls=" << objective.calls << " error=" << result.UserState().Error(0) << '\n';
            }
}

} // namespace

int main(int argc, char **argv)
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(9);
   const std::string selection = argc > 1 ? argv[1] : "historical";
   if (selection == "historical")
      Historical();
   else if (selection == "independent")
      Independent();
   else if (selection == "small")
      Small();
   else if (selection == "flat")
      Flat();
   else
      return 2;
}
