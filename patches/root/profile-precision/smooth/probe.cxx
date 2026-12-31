#include "Minuit2/ContoursError.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"

#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <string>
#include <string_view>
#include <vector>

using namespace ROOT::Minuit2;

struct Likelihood : FCNBase {
   int count;
   double offset, coupling, distance;
   bool bounded, single, trace;
   mutable unsigned calls = 0, nonfinite = 0, outside = 0, overflow = 0;

   Likelihood(int m, double c, double a, double d, bool b, bool s, bool t)
      : count(m), offset(c), coupling(a), distance(d), bounded(b), single(s), trace(t)
   {
   }

   template <class T>
   T Eval(T x, T y, T n) const
   {
      const T residual = (n - T(distance)) + T(coupling) * x + T(0.5) * y;
      if (count == 0)
         return T(offset) + (x * x + y * y + residual * residual);
      const T logRate = residual / std::sqrt(T(count));
      return T(offset) + (x * x + y * y + 2 * T(count) * (std::expm1(logRate) - logRate));
   }

   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      const bool finite = std::all_of(p.begin(), p.end(), [](double x) { return std::isfinite(x); });
      if (!finite)
         ++nonfinite;
      else if (bounded && p[2] < 0.)
         ++outside;
      const double value = single ? Eval<float>(p[0], p[1], p[2]) : Eval<double>(p[0], p[1], p[2]);
      if (finite && !std::isfinite(value))
         ++overflow;
      if (trace)
         std::clog << "FCN " << calls << ' ' << p[0] << ' ' << p[1] << ' ' << p[2] << ' ' << value << '\n';
      return value;
   }

   double Up() const override { return 1.; }
};

struct CallCounter {
   const Likelihood &f;
   const unsigned calls = f.calls, nonfinite = f.nonfinite, outside = f.outside, overflow = f.overflow;

   void Print(unsigned reported) const
   {
      std::cout << ',' << f.calls - calls << ',' << reported << ',' << f.nonfinite - nonfinite
                << ',' << f.outside - outside << ',' << f.overflow - overflow;
   }
};

void Run(const Likelihood &f, bool shifted, const std::string &key)
{
   MnUserParameterState state;
   state.Add("x", shifted ? 0.15 : 0., 0.2);
   state.Add("y", shifted ? -0.09 : 0., 0.2);
   state.Add("n", f.distance + (shifted ? 0.2 : 0.), 0.2 * std::hypot(1., f.coupling, 0.5));
   if (f.bounded)
      state.SetLowerLimit(2, 0.);
   if (f.single)
      state.SetPrecision(1.e-7);

   CallCounter fitCalls{f};
   const auto minimum = MnMigrad(f, state)();
   const auto &fit = minimum.UserState();
   std::cout << key << ",fit," << minimum.IsValid() << ',' << fit.CovarianceStatus()
             << ',' << minimum.Fval() << ',' << fit.Value(0) << ',' << fit.Value(1)
             << ',' << fit.Value(2);
   fitCalls.Print(minimum.NFcn());
   for (unsigned i = 0; i < 3; ++i)
      std::cout << ',' << (fit.HasCovariance() ? fit.Covariance()(i, i) : -1.);
   std::cout << '\n';
   if (!minimum.IsValid())
      return;

   for (unsigned index = 0; index < 2; ++index) {
      CallCounter minosCalls{f};
      const auto minos = MnMinos(f, minimum).Minos(index);
      std::array<bool, 2> refined{false, false};
#ifdef PROFILE_QUARTIC
      refined = {minos.LowerRefined(), minos.UpperRefined()};
#endif
      std::cout << key << ",minos," << index << ',' << minos.LowerValid() << ',' << minos.UpperValid()
                << ',' << refined[0] << ',' << refined[1] << ',' << fit.Value(index) + minos.Lower()
                << ',' << fit.Value(index) + minos.Upper();
      minosCalls.Print(minos.NFcn());
      std::cout << '\n';
   }

   CallCounter contourCalls{f};
   const auto contour = MnContours(f, minimum).Contour(0, 1, 8);
   std::cout << key << ",contour," << contour().size();
   contourCalls.Print(contour.NFcn());
   for (auto [x, y] : contour())
      std::cout << ',' << x << ',' << y;
   std::cout << '\n';
}

int main(int argc, char **argv)
{
   const std::string_view selected = argc > 1 ? argv[1] : "";
   const bool trace = argc > 2 && std::string_view(argv[2]) == "trace";
   MnPrint::SetGlobalLevel(trace ? 3 : -1);
   std::cout << std::setprecision(17);
   std::clog << std::setprecision(17);
   for (int count : {0, 1, 4, 16})
      for (int offset : {0, 64, 256, 1024, 4096})
         for (int coupling : {35, 90, 180})
            for (int distance : {5, 20, 60, 150})
               for (bool bounded : {false, true})
                  for (bool shifted : {false, true})
                     for (bool single : {true, false}) {
                        const auto key = std::to_string(count) + "/" + std::to_string(offset) + "/" +
                           std::to_string(coupling) + "/" + std::to_string(distance) + "/" +
                           std::to_string(bounded) + "/" + std::to_string(shifted) + "/" +
                           std::to_string(single);
                        if (selected.empty() || key == selected)
                           Run(Likelihood(count, offset, coupling / 100., distance / 100., bounded, single, trace),
                               shifted, key);
                     }
}
