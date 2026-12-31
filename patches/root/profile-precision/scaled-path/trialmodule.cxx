#define PY_SSIZE_T_CLEAN
#include <Python.h>

#include "Minuit2/ContoursError.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnSimplex.h"

#include <algorithm>
#include <cmath>
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

namespace {
struct PythonError {};

struct PythonDeleter {
   void operator()(PyObject *p) const { Py_XDECREF(p); }
};
using Object = std::unique_ptr<PyObject, PythonDeleter>;

Object Check(PyObject *value)
{
   if (!value)
      throw PythonError{};
   return Object(value);
}

double Number(PyObject *value)
{
   const double result = PyFloat_AsDouble(value);
   if (PyErr_Occurred())
      throw PythonError{};
   return result;
}

Object Tuple(const std::vector<double> &values)
{
   auto result = Check(PyTuple_New(values.size()));
   for (unsigned i = 0; i < values.size(); ++i)
      PyTuple_SET_ITEM(result.get(), i, Check(PyFloat_FromDouble(values[i])).release());
   return result;
}

std::vector<double> Sequence(PyObject *value)
{
   auto sequence = Check(PySequence_Fast(value, "A numeric sequence was expected"));
   const auto n = PySequence_Fast_GET_SIZE(sequence.get());
   std::vector<double> result(n);
   for (Py_ssize_t i = 0; i < n; ++i)
      result[i] = Number(PySequence_Fast_GET_ITEM(sequence.get(), i));
   return result;
}

struct Callback final : FCNBase {
   Callback(PyObject *fcn, PyObject *gradient, double up) : fFcn(fcn), fGradient(gradient), fUp(up) {}

   double Up() const override { return fUp; }

   double operator()(const std::vector<double> &p) const override
   {
      ++fCalls;
      fNonfinite += !std::all_of(p.begin(), p.end(), [](double x) { return std::isfinite(x); });
      const auto args = Tuple(p);
      const auto result = Check(PyObject_CallObject(fFcn, args.get()));
      return Number(result.get());
   }

   bool HasGradient() const override { return fGradient != Py_None; }

   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      ++fGradCalls;
      fGradNonfinite += !std::all_of(p.begin(), p.end(), [](double x) { return std::isfinite(x); });
      const auto args = Tuple(p);
      const auto result = Check(PyObject_CallObject(fGradient, args.get()));
      return Sequence(result.get());
   }

   PyObject *fFcn;
   PyObject *fGradient;
   double fUp;
   mutable unsigned fCalls = 0;
   mutable unsigned fGradCalls = 0;
   mutable unsigned fNonfinite = 0;
   mutable unsigned fGradNonfinite = 0;
};

struct Counter {
   explicit Counter(const Callback &f) : f(f), calls(f.fCalls), gradient(f.fGradCalls),
     nonfinite(f.fNonfinite), gradientNonfinite(f.fGradNonfinite) {}

   Object Result(unsigned reported) const
   {
      return Check(Py_BuildValue("(IIIII)", f.fCalls - calls, f.fGradCalls - gradient, f.fNonfinite - nonfinite,
                                 f.fGradNonfinite - gradientNonfinite, reported));
   }

   const Callback &f;
   unsigned calls, gradient, nonfinite, gradientNonfinite;
};

PyObject *Run(PyObject *, PyObject *args)
{
   PyObject *fcn = nullptr;
   PyObject *gradient = nullptr;
   PyObject *values = nullptr;
   PyObject *errors = nullptr;
   PyObject *limits = nullptr;
   PyObject *profiles = nullptr;
   PyObject *contour = nullptr;
   PyObject *reference = Py_None;
   double precision, up;
   unsigned strategy = 1;
   double contourUp = 0.;
   int retryParent = 0;
   if (!PyArg_ParseTuple(args, "OOOOOddOO|IpOd", &fcn, &gradient, &values, &errors, &limits,
                         &precision, &up, &profiles, &contour, &strategy, &retryParent, &reference, &contourUp))
      return nullptr;
   try {
      if (!PyCallable_Check(fcn) || (gradient != Py_None && !PyCallable_Check(gradient))) {
         PyErr_SetString(PyExc_TypeError, "Callables expected");
         return nullptr;
      }
      MnUserParameterState state;
      const auto p = Sequence(values);
      const auto e = Sequence(errors);
      const auto lim = Check(PySequence_Fast(limits, "Expected parameter limits"));
      if (e.size() != p.size() || std::size_t(PySequence_Fast_GET_SIZE(lim.get())) != p.size()) {
         PyErr_SetString(PyExc_ValueError, "Parameter list lengths disagree");
         return nullptr;
      }
      for (unsigned i = 0; i < p.size(); ++i) {
         state.Add("p" + std::to_string(i), p[i], e[i]);
         const auto bound = Sequence(PySequence_Fast_GET_ITEM(lim.get(), i));
         if (bound.size() != 2u) {
            PyErr_SetString(PyExc_ValueError, "Two limits expected");
            return nullptr;
         }
         if (std::isfinite(bound[0]) && std::isfinite(bound[1]))
            state.SetLimits(i, bound[0], bound[1]);
         else if (std::isfinite(bound[0]))
            state.SetLowerLimit(i, bound[0]);
         else if (std::isfinite(bound[1]))
            state.SetUpperLimit(i, bound[1]);
      }
      if (precision > 0.)
         state.SetPrecision(precision);
      Callback f(fcn, gradient, up);
      const Counter parentCalls(f);
      const auto makeMinimum = [&]() {
         if (reference == Py_None)
            return MnMigrad(f, state, MnStrategy{strategy})();

         // Import the same mathematical objective minimized in double, with
         // its covariance, and reevaluate the centre in the trial objective.
         // This control isolates the conditional numerical problem from the
         // parent convergence problem.
         auto referenceState = state;
         referenceState.SetPrecision(MnMachinePrecision{}.Eps());
         const Callback control(reference, Py_None, up);
         const auto precise = MnMigrad(control, referenceState, MnStrategy{strategy})(0, 0.001);
         if (!precise.IsValid())
            throw std::runtime_error("Double-reference parent failed");
         const auto &p = precise.Parameters();
         MinimumParameters parameters(p.Vec(), p.Dirin(), f(precise.UserState().Params()));
         MinimumState imported(parameters, precise.Error(), precise.Grad(), precise.Edm(), f.fCalls);
         auto trafo = precise.Seed().Trafo();
         trafo.SetPrecision(precision);
         return FunctionMinimum(MinimumSeed(imported, trafo), std::vector<MinimumState>{imported}, up);
      };
      auto fit = makeMinimum();
      unsigned parentFunctionCalls = fit.NFcn();
      for (unsigned attempt = 0; retryParent && attempt < 4 && !fit.IsValid(); ++attempt) {
         const auto simplex = MnSimplex(f, fit.UserState(), MnStrategy{strategy})();
         parentFunctionCalls += simplex.NFcn();
         fit = MnMigrad(f, simplex.UserState(), MnStrategy{2})();
         parentFunctionCalls += fit.NFcn();
      }
      const auto &parent = fit.UserState();
      auto parentRow = Check(Py_BuildValue("(iiddNN)", fit.IsValid(), parent.CovarianceStatus(), fit.Fval(), fit.Edm(),
                                           Tuple(parent.Params()).release(), parentCalls.Result(parentFunctionCalls).release()));
      auto sides = Check(PyList_New(0));
      auto vertices = Check(PyList_New(0));
      auto contourCalls = Check(Py_BuildValue("(IIIII)", 0u, 0u, 0u, 0u, 0u));
      if (fit.IsValid()) {
         const MnMinos minos(f, fit, strategy);
         for (double index : Sequence(profiles)) {
            const unsigned i = unsigned(index);
            if (i >= p.size())
               throw std::runtime_error("Profile index out of bounds");
            const Counter counter(f);
            const auto error = minos.Minos(i);
            auto lower = Check(Py_BuildValue("(iid)", error.LowerValid(), error.AtLowerLimit(),
                                             parent.Value(i) + error.Lower()));
            auto upper = Check(Py_BuildValue("(iid)", error.UpperValid(), error.AtUpperLimit(),
                                             parent.Value(i) + error.Upper()));
            auto row = Check(Py_BuildValue("(INNN)", i, lower.release(), upper.release(),
                                           counter.Result(error.NFcn()).release()));
            if (PyList_Append(sides.get(), row.get()) < 0)
               throw PythonError{};
         }
         if (contour != Py_None) {
            const auto indices = Sequence(contour);
            if (indices.size() != 2u || unsigned(indices[0]) >= p.size() || unsigned(indices[1]) >= p.size())
               throw std::runtime_error("Contour indices out of bounds");
            const Counter counter(f);
            if (contourUp > 0.) {
               f.fUp = contourUp;
            }
            const auto points = MnContours(f, fit, strategy).Contour(unsigned(indices[0]), unsigned(indices[1]), 8);
            for (const auto point : points()) {
               auto row = Check(Py_BuildValue("(dd)", point.first, point.second));
               if (PyList_Append(vertices.get(), row.get()) < 0)
                  throw PythonError{};
            }
            contourCalls = counter.Result(points.NFcn());
         }
      }
      return Check(Py_BuildValue("(NNNN)", parentRow.release(), sides.release(), vertices.release(),
                                 contourCalls.release())).release();
   } catch (const PythonError &) {
      return nullptr;
   } catch (const std::exception &error) {
      PyErr_SetString(PyExc_RuntimeError, error.what());
      return nullptr;
   }
}

PyMethodDef Methods[] = {
   {"run", Run, METH_VARARGS, "Run direct standalone MIGRAD and MINOS."},
   {nullptr, nullptr, 0, nullptr}
};

PyModuleDef Module = {
   PyModuleDef_HEAD_INIT, "_trial", nullptr, -1, Methods, nullptr, nullptr, nullptr, nullptr
};
}

PyMODINIT_FUNC PyInit__trial(void)
{
   MnPrint::SetGlobalLevel(-1);
   return PyModule_Create(&Module);
}
