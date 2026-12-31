#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnCross.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnSimplex.h"
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

namespace py = pybind11;
using namespace ROOT::Minuit2;

namespace {
struct Poisson : FCNBase {
   py::function value;
   py::object gradient;
   mutable unsigned calls = 0;

   Poisson(py::function value, py::object gradient) : value(std::move(value)), gradient(std::move(gradient)) {}
   double Up() const override { return 0.5; }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      return value(p[0], p[1], p[2], p[3]).cast<double>();
   }
   bool HasGradient() const override { return !gradient.is_none(); }
   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      return gradient(p[0], p[1], p[2], p[3]).cast<std::vector<double>>();
   }
};

py::dict Measure(py::function value, bool single, py::object gradient)
{
   Poisson plain(value, py::none()), analytic(value, gradient);
   MnPrint::SetGlobalLevel(-1);
   MnUserParameterState state;
   state.Add("b", 15., 0.15);
   state.Add("s", 60., 0.60);
   state.Add("mu", 14., 0.14);
   state.Add("sig", 4., 0.04, 0.5, 10.);
   state.SetLowerLimit(0, 0.);
   state.SetLowerLimit(1, 0.);
   if (single)
      state.SetPrecision(1e-7);
   auto parent = MnMigrad(plain, state, MnStrategy(1))();
   for (unsigned attempt = 1; attempt < 5 && !parent.IsValid() && !parent.HasReachedCallLimit(); ++attempt) {
      auto start = parent.UserState();
      if (single)
         start.SetPrecision(1e-7);
      auto simpler = MnSimplex(plain, start, MnStrategy(2))();
      start = simpler.UserState();
      if (single)
         start.SetPrecision(1e-7);
      parent = MnMigrad(plain, start, MnStrategy(2))();
   }
   auto &objective = analytic.HasGradient() ? analytic : plain;
   py::dict out;
   out["valid"] = parent.IsValid();
   out["center"] = parent.UserState().Params();
   out["fval"] = parent.Fval();
   out["errors"] = parent.UserState().Errors();
   auto parentCalls = plain.calls;
   py::list sides;
   if (parent.IsValid()) {
      MnMinos minos(objective, parent);
      for (unsigned index = 0; index < 4; ++index) {
         double center = parent.UserState().Value(index);
         auto hi = minos.Upval(index);
         auto lo = minos.Loval(index);
         MinosError error(index, center, lo, hi);
         for (int direction : {1, -1}) {
            bool upper = direction > 0;
            const auto &cross = upper ? hi : lo;
            auto delta = upper ? error.Upper() : error.Lower();
            sides.append(py::make_tuple(index, direction, cross.IsValid(), center + delta, cross.NFcn(),
                                        cross.AtLimit(), cross.AtMaxFcn(), cross.NewMinimum()));
         }
      }
   }
   out["sides"] = sides;
   out["parent_calls"] = parentCalls;
   out["profile_calls"] = analytic.HasGradient() ? analytic.calls : plain.calls - parentCalls;
   return out;
}
} // namespace

PYBIND11_MODULE(basin, module)
{
   module.def("measure", &Measure, py::arg("fcn"), py::arg("single"), py::arg("gradient") = py::none());
}
