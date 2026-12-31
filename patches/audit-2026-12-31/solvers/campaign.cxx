#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/FumiliFCNBase.h>
#include <Minuit2/FumiliMinimizer.h>
#include <Minuit2/MnFcn.h>
#include <Minuit2/MnLineSearch.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnMinimize.h>
#include <Minuit2/MnPrint.h>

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

class LineObjective : public FCNBase {
public:
   LineObjective(double minimum, double scale, double offset, double quartic)
      : minimum(minimum), scale(scale), offset(offset), quartic(quartic)
   {
   }

   double operator()(const std::vector<double> &x) const override
   {
      const double d = x[0] - minimum;
      const double square = d * d;
      return scale * square * (1. + quartic * square) + offset;
   }

   double Up() const override { return scale; }

private:
   double minimum;
   double scale;
   double offset;
   double quartic;
};

void Lines()
{
   unsigned int id = 0;
   for (double origin : {0., 1., 1024.})
      for (double move : {-2., -1., 0.125, 1., 16.})
         for (double ratio : {0.0009765625, 0.0078125, 0.015625, 0.03125, 0.0625, 0.25, 0.5, 1., 2., 4.})
            for (double scale : {0.000001, 0.125, 1., 1024.})
               for (double quartic : {0., 1.})
                  for (double offsetFactor : {-1., -0.5, 0., 1., 1024.})
                     for (double precision : {0., 1.e-7}) {
                        const double originalGap = scale * move * move * (1. + quartic * move * move);
                        const double offset = offsetFactor * originalGap;
                        LineObjective objective(origin, scale, offset, quartic);
                        MnFcn fcn(objective);
                        const double x = origin + move, step = -move / ratio;
                        const MnAlgebraicVector initial(std::vector<double>{x});
                        const MnAlgebraicVector direction(std::vector<double>{step});
                        const double slope = 2. * scale * move * (1. + 2. * quartic * move * move) * step;
                        const MinimumParameters parameters(initial, objective({x}));
                        MnMachinePrecision prec;
                        if (precision > 0.)
                           prec.SetPrecision(precision);
                        const auto result = MnLineSearch{}(fcn, parameters, direction, slope, prec);
                        const double actual = objective({x + result.X() * step});
                        const double normalizedGap = (actual - offset) / originalGap;
                        std::cout << id++ << ',' << offsetFactor << ',' << quartic << ',' << ratio << ',' << precision
                                  << ',' << normalizedGap << ',' << result.X() << ',' << fcn.NumOfCalls() << ','
                                  << (result.Y() == actual) << '\n';
                     }
}

class FitObjective : public FumiliFCNBase {
public:
   FitObjective(std::vector<double> widths, std::vector<double> center, unsigned int family, double up = 1.)
      : FumiliFCNBase(widths.size()), widths(std::move(widths)), center(std::move(center)), family(family), up(up)
   {
   }

   double operator()(const std::vector<double> &x) const override
   {
      if (calls == 0)
         initial = x;
      if (calls == 1)
         trial = x;
      ++calls;
      return Gap(x);
   }

   bool HasGradient() const override { return analytic; }
   double Up() const override { return up; }

   std::vector<double> Gradient(const std::vector<double> &x) const override
   {
      std::vector<double> gradient(x.size());
      Components(x, &gradient, nullptr);
      return gradient;
   }

   void EvaluateAll(const std::vector<double> &x) override
   {
      SetFCNValue(Components(x, &FumiliFCNBase::Gradient(), &FumiliFCNBase::Hessian()));
   }

   double Gap(const std::vector<double> &x) const { return Components(x, nullptr, nullptr); }

   std::vector<double> widths;
   std::vector<double> center;
   bool analytic = false;
   mutable std::vector<double> initial;
   mutable std::vector<double> trial;
   mutable unsigned int calls = 0;

private:
   unsigned int family;
   double up;

   double Components(const std::vector<double> &x, std::vector<double> *gradient, std::vector<double> *hessian) const
   {
      const std::size_t n = x.size();
      if (gradient)
         gradient->assign(n, 0.);
      if (hessian)
         hessian->assign(n * (n + 1) / 2, 0.);
      double value = 0.;
      const auto residual = [&](double r, std::size_t i, double di, std::size_t j, double dj) {
         value += r * r;
         if (gradient) {
            (*gradient)[i] += 2. * r * di;
            (*gradient)[j] += 2. * r * dj;
         }
         if (hessian) {
            (*hessian)[i * (i + 1) / 2 + i] += 2. * di * di;
            (*hessian)[j * (j + 1) / 2 + j] += 2. * dj * dj;
            if (i != j)
               (*hessian)[i * (i + 1) / 2 + j] += 2. * di * dj;
         }
      };
      for (std::size_t i = 0; i < n; ++i) {
         const double u = (x[i] - center[i]) / widths[i];
         residual(u, i, 1. / widths[i], i, 0.);
         if (i > 0 && family > 0) {
            const double v = (x[i - 1] - center[i - 1]) / widths[i - 1];
            if (family == 1)
               residual(2. * u - 1.5 * v, i, 2. / widths[i], i - 1, -1.5 / widths[i - 1]);
            else
               residual(3. * (u - v * v), i, 3. / widths[i], i - 1, -6. * v / widths[i - 1]);
         }
      }
      return value;
   }
};

void Fumili(unsigned int campaign)
{
   std::mt19937 rng(campaign ? 977 : 41);
   const auto random = [&] { return double(rng()) / double(rng.max()); };
   unsigned int id = 0;
   for (unsigned int family : {0, 1, 2})
      for (unsigned int n : {1, 2, 5})
         for (unsigned int k = 0; k < 150; ++k) {
            std::vector<double> widths(n), center(n), start(n);
            for (unsigned int i = 0; i < n; ++i) {
               widths[i] = std::pow(10., (2. * random() - 1.) * (campaign ? 4. : 3.));
               center[i] = (2. * random() - 1.) * widths[i];
               start[i] = center[i] + (6. * random() - 3.) * widths[i];
            }
            const double up = k % 5 == 0 ? 0.5 : 1.;
            for (const std::string method : {"ls", "tr", "trs"}) {
               FitObjective objective(widths, center, family, up);
               MnUserParameterState state;
               for (unsigned int i = 0; i < n; ++i)
                  state.Add("p" + std::to_string(i), start[i], 0.3 * widths[i]);
               if (k % 7 == 0)
                  state.SetPrecision(1.e-7);
               const unsigned int strategy = k % 3;
               const unsigned int budget = k % 11 == 0 ? 20 : 350;
               FumiliMinimizer minimizer;
               minimizer.SetMethod(method);
               const auto result = minimizer.Minimize(objective, state, MnStrategy(strategy), budget, 0.1);
               double squaredNorm = 0., startNorm = 0.;
               if (!objective.trial.empty()) {
                  const auto &callback = static_cast<const FumiliFCNBase &>(objective);
                  objective.EvaluateAll(objective.initial);
                  for (unsigned int i = 0; i < n; ++i) {
                     const double dx = objective.trial[i] - objective.initial[i];
                     squaredNorm += dx * dx * (method == "trs" ? callback.Hessian(i, i) : 1.);
                     startNorm += objective.initial[i] * objective.initial[i];
                  }
               }
               const double radius = 0.3 * std::max(1., std::sqrt(startNorm));
               unsigned int ascent = 0, nonfinite = 0;
               double previous = objective.Gap(start);
               for (const auto &point : result.States()) {
                  const double current = point.Fval();
                  ascent += current > previous + 1.e-10 * std::max(1., std::abs(previous));
                  nonfinite += !std::isfinite(current);
                  previous = current;
               }
               std::cout << id++ << ',' << family << ',' << n << ',' << method << ',' << strategy << ',' << budget << ','
                         << result.IsValid() << ',' << result.HasReachedCallLimit() << ',' << result.IsAboveMaxEdm()
                         << ',' << result.Fval() / up << ',' << result.Edm() / up << ',' << result.NFcn() << ','
                         << objective.calls << ',' << std::sqrt(squaredNorm) / radius << ',' << ascent << ','
                         << nonfinite << '\n';
            }
         }
}

void Combined(unsigned int campaign)
{
   std::mt19937 rng(campaign ? 1609 : 31);
   const auto random = [&] { return double(rng()) / double(rng.max()); };
   unsigned int id = 0;
   for (unsigned int family : {0, 1, 2})
      for (unsigned int n : {2, 3, 5})
         for (unsigned int k = 0; k < 120; ++k) {
            std::vector<double> widths(n), center(n), start(n);
            for (unsigned int i = 0; i < n; ++i) {
               widths[i] = std::pow(10., (2. * random() - 1.) * (campaign ? 3. : 2.));
               center[i] = (2. * random() - 1.) * widths[i];
               start[i] = center[i] + (6. * random() - 3.) * widths[i];
            }
            MnUserParameterState state;
            for (unsigned int i = 0; i < n; ++i) {
               const auto name = "p" + std::to_string(i);
               if (k % 4 == 0)
                  state.Add(name, start[i], 0.3 * widths[i], center[i] - 4. * widths[i], center[i] + 4. * widths[i]);
               else
                  state.Add(name, start[i], 0.3 * widths[i]);
            }
            if (k % 7 == 0)
               state.SetPrecision(1.e-7);
            FitObjective objective(widths, center, family);
            objective.analytic = k % 2 == 0;
            const MnStrategy strategy(k % 3);
            for (const unsigned int budget : {4, 10, 20, 40, 60, 120, 350}) {
               objective.calls = 0;
               const auto first = MnMigrad(objective, state, strategy)(budget);
               const auto firstCalls = objective.calls;
               objective.calls = 0;
               const auto combined = MnMinimize(objective, state, strategy)(budget);
               std::cout << id++ << ',' << budget << ',' << first.IsValid() << ',' << first.HasReachedCallLimit()
                         << ',' << first.Fval() << ',' << first.Edm() << ',' << first.NFcn() << ',' << firstCalls
                         << ',' << combined.IsValid() << ',' << combined.HasReachedCallLimit() << ',' << combined.Fval()
                         << ',' << combined.Edm() << ',' << combined.NFcn() << ',' << objective.calls << '\n';
            }
         }
}

} // namespace

int main(int argc, char **argv)
{
   if (argc < 2)
      return 2;

   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   const std::string selection = argv[1];
   const unsigned int campaign = argc > 2 ? std::stoul(argv[2]) : 0;
   if (selection == "lines")
      Lines();
   else if (selection == "fumili")
      Fumili(campaign);
   else if (selection == "combined")
      Combined(campaign);
   else
      return 2;
}
