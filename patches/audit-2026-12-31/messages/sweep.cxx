#include "Minuit2/ContoursError.h"
#include "Minuit2/FunctionMinimum.h"

#include "Minuit2/FCNBase.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <limits>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

namespace {

struct Message {
   int level;
   std::string text;
};

std::vector<Message> messages;
constexpr auto kLine = "No improvement in line search";
constexpr auto kGradient = "Analytical calculator";

enum Shape { quadratic, curved, rounded, flat, wrongGradient, zeroGradient, nanGradient, nearLimit, clipped };

struct Model final : FCNBase {
   Shape shape;
   double scale;
   double offset;
   double center;
   double correlation;
   bool analytic;
   mutable unsigned calls = 0;
   mutable std::uint64_t path = 0;

   Model(Shape type, double s, double o, double c, double r, bool grad)
      : shape(type), scale(s), offset(o), center(c), correlation(r), analytic(grad)
   {
   }

   double Up() const override { return 1.; }
   bool HasGradient() const override { return analytic; }
   double Loss(double x, double y) const
   {
      double u = x - center;
      if (shape == nearLimit)
         return scale * u * u;
      if (shape == curved)
         y -= u * u;
      if (shape == flat)
         return scale * (u * u / (1. + u * u));
      return scale * (u * u + (y + correlation * u) * (y + correlation * u));
   }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      for (double coordinate : p) {
         std::uint64_t bits;
         std::memcpy(&bits, &coordinate, sizeof(bits));
         path = (path ^ bits) * 1099511628211ULL;
      }
      double value = offset + Loss(p[0], p.size() > 1 ? p[1] : 0.);
      return shape == rounded ? static_cast<float>(value) : value;
   }

   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      const double u = p[0] - center;
      if (shape == zeroGradient)
         return {0., 0.};
      if (shape == nanGradient && std::abs(u) < .001)
         return {std::numeric_limits<double>::quiet_NaN(), 0.};
      if (shape == wrongGradient)
         return {1.e-9, 1.e-9};
      if (shape == flat)
         return {2. * scale * u / std::pow(1. + u * u, 2), 0.};
      if (shape == nearLimit)
         return {2. * scale * u};
      const double v = p[1] + correlation * u - (shape == curved ? u * u : 0.);
      const double dvdu = correlation - (shape == curved ? 2. * u : 0.);
      return {2. * scale * (u + v * dvdu), 2. * scale * v};
   }
};

// Results go to stdout. Messages have the same operation key on stderr.
void PrintMessages(const char *phase, unsigned id)
{
   for (auto &message : messages) {
      // Timing and other debug messages are omitted from this comparison.
      if (message.level > 1 && message.text.find(kLine) == std::string::npos
          && message.text.find(kGradient) == std::string::npos)
         continue;
      std::replace(message.text.begin(), message.text.end(), '\n', ' ');
      std::replace(message.text.begin(), message.text.end(), '\t', ' ');
      std::cerr << phase << '\t' << id << '\t' << message.level << '\t' << message.text << '\n';
   }
   messages.clear();
}

void PrintMinimum(const char *phase, unsigned id, const Model &fcn, const FunctionMinimum &min)
{
   const auto state = min.UserState();
   const double y = state.Params().size() > 1 ? state.Value(1) : 0.;
   std::cout << phase << '\t' << id << '\t' << min.IsValid() << '\t' << min.HasReachedCallLimit() << '\t'
             << min.IsAboveMaxEdm() << '\t' << min.HesseFailed() << '\t' << min.HasMadePosDefCovar() << '\t'
             << fcn.Loss(state.Value(0), y) << '\t' << min.Fval() << '\t' << min.Edm() << '\t'
             << min.NFcn() << '\t' << fcn.calls << '\t' << fcn.path;
   for (double value : state.Params())
      std::cout << '\t' << value;
   for (double error : state.Errors())
      std::cout << '\t' << error;
   if (state.HasCovariance())
      for (double value : state.Covariance().Data())
         std::cout << '\t' << value;
   std::cout << '\n';
   PrintMessages(phase, id);
}

void Run(unsigned id, Shape shape, double scale, double offset, double center, double correlation,
         double start, double step, double precision, unsigned strategy, unsigned budget,
         bool analytic, bool bounded, bool profiles)
{
   Model fcn(shape, scale, offset, center, correlation, analytic);
   MnUserParameterState state;
   state.Add("x", start, step);
   if (shape != nearLimit)
      state.Add("y", start * .71, step);
   if (shape == nearLimit)
      state.SetLowerLimit(0, 0.);
   else if (bounded) {
      state.SetLimits(0, -.2, .2);
      state.SetLimits(1, -.2, .2);
   }
   if (precision)
      state.SetPrecision(precision);

   const MnStrategy strat(strategy);
   auto min = MnMigrad(fcn, state, strat)(budget);
   PrintMinimum("MIGRAD", id, fcn, min);

   if (!min.IsValid())
      return;

   // Independent explicit HESSE and profiles from the same MIGRAD result.
   FunctionMinimum hes(min.Seed(), min.States(), min.Up());
   MnHesse{strat}(fcn, hes, budget);
   PrintMinimum("HESSE", id, fcn, hes);

   if (profiles && min.HasValidCovariance() && shape != nearLimit) {
      unsigned before = fcn.calls;
      const auto interval = MnMinos(fcn, min, strat).Minos(0, budget);
      std::cout << "MINOS\t" << id << '\t' << interval.IsValid() << '\t' << interval.AtLowerLimit() << '\t'
                << interval.AtUpperLimit() << '\t' << interval.LowerValid() << '\t' << interval.UpperValid() << '\t'
                << interval.Lower() << '\t' << interval.Upper() << '\t' << interval.NFcn() << '\t'
                << fcn.calls - before << '\t' << fcn.path << '\n';
      PrintMessages("MINOS", id);
      if (id % 8 == 0 && budget == 0) {
         before = fcn.calls;
         const auto contour = MnContours(fcn, min, strat).Contour(0, 1, 12);
         std::cout << "CONTOUR\t" << id << '\t' << (contour().size() == 12) << '\t'
                   << contour().size() << '\t' << contour.NFcn() << '\t' << fcn.calls - before << '\t'
                   << fcn.path;
         for (const auto &[x, y] : contour())
            std::cout << '\t' << x << '\t' << y;
         std::cout << '\n';
         PrintMessages("CONTOUR", id);
      }
   }
}

} // namespace

// Custom standalone sink. The archive's default sink object is omitted by the linker.
void MnPrint::Impl(MnPrint::Verbosity level, const std::string &text)
{
   if (level <= MnPrint::eWarn || text.find(kLine) != std::string::npos || text.find(kGradient) != std::string::npos)
      messages.push_back({static_cast<int>(level), text});
}

int main(int argc, char **argv)
{
   const int round = argc > 1 ? std::stoi(argv[1]) : 1;
   MnPrint::SetGlobalLevel(argc > 2 ? std::stoi(argv[2]) : 1);
   std::cout << std::setprecision(17);
   unsigned id = 0;
   if (round == 1) {
      for (auto shape : {quadratic, curved, rounded})
         for (double scale : {.01, 1., 100.})
            for (double offset : {0., 1.e4, 1.e8})
               for (double start : {.001, .05, .18, 1.})
                  for (double correlation : {0., .9, 20.})
                     for (auto strategy : {0U, 1U, 2U})
                        for (auto budget : {0U, 16U, 40U})
                           for (bool analytic : {false, true}) {
                              const bool bounded = (id / 6) % 2;
                              Run(id++, shape, scale, offset, .01, correlation, bounded ? std::min(start, .2) : start,
                                  .02, shape == rounded ? 1.e-7 : 0., strategy, budget, analytic, bounded, true);
                           }
   } else if (round == 2) {
      for (auto shape : {quadratic, curved, flat, wrongGradient, zeroGradient, nanGradient, nearLimit, clipped})
         for (double scale : {1.e-4, 1., 1.e4})
            for (double offset : {0., 1.e5, 1.e12})
               for (double start : {0., .025, 1., 10.})
                  for (double step : {.001, .2})
                     for (double precision : {0., 1.e-7})
                        for (auto strategy : {0U, 1U, 2U}) {
                           const bool needsGradient = shape == wrongGradient || shape == zeroGradient || shape == nanGradient;
                           const bool bounded = shape == clipped;
                           const bool analytic = needsGradient || (id % 2 == 0);
                           Run(id++, shape, scale, offset, shape == nearLimit || bounded ? 0. : .01, 2.,
                               bounded ? std::min(start, .2) : start, step, precision, strategy, 0,
                               analytic, bounded, !needsGradient && shape != flat);
                        }
   } else {
      Run(0, nearLimit, 1., 1.e5, 0., 0., 0., .001, 0., 0, 0, false, false, false);
      Run(1, quadratic, 1., 0., .01, .5, 1., .01, 0., 2, 0, true, false, false);
      Run(2, wrongGradient, 1.e4, 1.e12, .01, 2., 10., .001, 0., 1, 0, true, false, false);
      Run(3, curved, 1.e-4, 1.e12, .01, 2., 10., .2, 0., 0, 0, true, false, false);
      Run(4, flat, 1.e4, 1.e12, .01, 2., 10., .001, 1.e-7, 0, 0, false, false, false);
      Run(8, curved, .01, 1.e4, .01, 0., 1., .02, 0., 1, 0, false, false, true);
   }
}
