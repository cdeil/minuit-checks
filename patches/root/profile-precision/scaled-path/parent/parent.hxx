struct BudgetExhausted {};

struct Budgeted final : FCNBase {
   Budgeted(const Callback &base, unsigned budget) : base(base), stop(base.fCalls + budget) {}
   double Up() const override { return base.Up(); }
   double operator()(const std::vector<double> &p) const override
   {
      if (base.fCalls >= stop)
         throw BudgetExhausted{};
      if (!std::all_of(p.begin(), p.end(), [](double x) { return std::isfinite(x); }))
         throw std::domain_error("nonfinite coordinates");
      return base(p);
   }
   unsigned Remaining() const { return stop - base.fCalls; }
   const Callback &base;
   unsigned stop;
};

struct ActiveBudget {
   const Budgeted *pointer;
};

ActiveBudget *GetActiveBudget(PyObject *capsule)
{
   return static_cast<ActiveBudget *>(PyCapsule_GetPointer(capsule, "parent-budget"));
}

void DestroyActiveBudget(PyObject *capsule)
{
   delete GetActiveBudget(capsule);
}

PyObject *CallBudgeted(PyObject *capsule, PyObject *args)
{
   const auto *active = GetActiveBudget(capsule);
   if (!active)
      return nullptr;
   const auto *counted = active->pointer;
   if (!counted) {
      PyErr_SetString(PyExc_RuntimeError, "Parent search callback expired");
      return nullptr;
   }
   try {
      return PyFloat_FromDouble((*counted)(Sequence(args)));
   } catch (const BudgetExhausted &) {
      PyErr_SetString(PyExc_RuntimeError, "Parent search call budget exhausted");
      return nullptr;
   } catch (const std::domain_error &) {
      PyErr_SetString(PyExc_ValueError, "Nonfinite parent trial coordinates");
      return nullptr;
   } catch (const PythonError &) {
      return nullptr;
   }
}

Object Describe(const FunctionMinimum &fit)
{
   const auto &state = fit.UserState();
   const auto &cov = state.Covariance();
   std::vector<double> matrix;
   if (state.HasCovariance()) {
      for (unsigned i = 0; i < cov.Nrow(); ++i)
         for (unsigned j = 0; j < cov.Nrow(); ++j)
            matrix.push_back(cov(i, j));
   }
   return Check(Py_BuildValue("(iiddNNiiiiiid)", fit.IsValid(), state.CovarianceStatus(), fit.Fval(), fit.Edm(),
       Tuple(state.Params()).release(), Tuple(matrix).release(),
       fit.HasAccurateCovar(), fit.HasPosDefCovar(), fit.HasMadePosDefCovar(), fit.HesseFailed(),
       fit.Error().HasReachedCallLimit(), fit.IsAboveMaxEdm(), state.Precision().Eps()));
}

struct Refinement {
   std::string reason = "disabled";
   std::optional<FunctionMinimum> candidate;
   std::optional<FunctionMinimum> beforeHesse;
   Object search;
};

Refinement Refine(const Callback &f, const FunctionMinimum &fit, const std::string &method,
                  unsigned budget, PyObject *search)
{
   Refinement result;
   if (method == "none")
      return result;
   const bool calibrated = method == "model-calibrated";
   const bool central = calibrated || method == "model-central";
   const bool direct = central || method == "model";
   const bool hasModel = direct || method == "model-migrad";
   if (!hasModel && method != "tight" && method != "tightest" && method != "simplex")
      throw std::invalid_argument("Unknown parent refinement method");
   const auto &original = fit.UserState();
   const auto p = original.Params();
   const auto &c = original.Covariance();
   const auto n = original.VariableParameters();
   const double up = f.Up();
   const double epsilon = original.Precision().Eps();
   if (!fit.IsValid() || original.CovarianceStatus() != 3 || !fit.HasAccurateCovar() ||
       !fit.HasPosDefCovar() || fit.HasMadePosDefCovar() || n == 0 || n > 8 ||
       !(epsilon >= 1e-8 && epsilon <= 1e-4) || !(up > 0) || !budget || f.HasGradient()) {
      result.reason = "ineligible";
      return result;
   }
   const double noise = epsilon * (std::abs(fit.Fval()) + up);
   if (!(noise > 0 && noise <= 0.003 * up)) {
      result.reason = "noise-to-up";
      return result;
   }
   auto start = original;
   const auto initialCalls = f.fCalls;
   if (hasModel) {
      if (!PyCallable_Check(search))
         throw std::runtime_error("Expected a callable local model");
      std::vector<double> lower(p.size(), -INFINITY), upper(p.size(), INFINITY), indices, flat;
      for (unsigned i = 0; i < n; ++i) {
         const auto ext = original.ExtOfInt(i);
         indices.push_back(ext);
         const auto &axis = original.Parameter(ext);
         if (axis.HasLowerLimit())
            lower[ext] = axis.LowerLimit();
         if (axis.HasUpperLimit())
            upper[ext] = axis.UpperLimit();
         for (unsigned j = 0; j < n; ++j)
            flat.push_back(c(i, j));
      }
      const Budgeted forSearch(f, budget / 2);
      static PyMethodDef searchMethod = {"evaluate", CallBudgeted, METH_VARARGS, nullptr};
      auto active = std::make_unique<ActiveBudget>(ActiveBudget{&forSearch});
      const auto capsule = Check(PyCapsule_New(active.get(), "parent-budget", DestroyActiveBudget));
      auto *current = active.release();
      const auto evaluate = Check(PyCFunction_New(&searchMethod, capsule.get()));
      auto *response = PyObject_CallFunction(search, "ONNNNNdddI", evaluate.get(),
          Tuple(p).release(), Tuple(indices).release(), Tuple(flat).release(), Tuple(lower).release(),
          Tuple(upper).release(), up, epsilon, fit.Fval(), budget / 2);
      current->pointer = nullptr;
      result.search = Check(response);
      result.search = Check(PySequence_Fast(result.search.get(), "Expected a model result"));
      if (PySequence_Fast_GET_SIZE(result.search.get()) != 4)
         throw std::invalid_argument("Expected four fields from the parent model");
      auto *point = PySequence_Fast_GET_ITEM(result.search.get(), 1);
      if (point == Py_None) {
         auto reason = Check(PyObject_Str(PySequence_Fast_GET_ITEM(result.search.get(), 0)));
         result.reason = PyUnicode_AsUTF8(reason.get());
         return result;
      }
      const auto proposed = Sequence(point);
      if (proposed.size() != p.size())
         throw std::runtime_error("Invalid model coordinate size");
      for (unsigned i = 0; i < n; ++i) {
         const auto ext = original.ExtOfInt(i);
         if (!std::isfinite(proposed[ext]) || proposed[ext] <= lower[ext] || proposed[ext] >= upper[ext])
            throw std::invalid_argument("Invalid coordinate from the parent model");
         start.SetValue(ext, proposed[ext]);
      }
   }
   const auto modelField = [&](const char *key, unsigned size) {
      auto *detail = PySequence_Fast_GET_ITEM(result.search.get(), 3);
      auto *value = PyDict_Check(detail) ? PyDict_GetItemString(detail, key) : nullptr;
      if (!value)
         throw std::invalid_argument("Parent model is missing a diagnostic");
      auto coordinates = Sequence(value);
      if (coordinates.size() != size)
         throw std::invalid_argument("Wrong parent model diagnostic size");
      return coordinates;
   };
   try {
      const auto searchCalls = f.fCalls - initialCalls;
      if (budget <= searchCalls) {
         result.reason = "budget";
         return result;
      }
      const Budgeted counted(f, budget - searchCalls);
      auto candidate = [&]() {
         if (direct) {
            const auto v = counted(start.Params());
            const MinimumParameters parameters(MnAlgebraicVector(start.IntParameters()), v);
            // Seed solely for an explicit HESSE. The EDM and covariance below are not accepted as results.
            auto gradient = fit.Grad();
            if (calibrated) {
               const auto step = modelField("external_hesse_steps", n);
               const auto slope = modelField("external_gradient", n);
               MnAlgebraicVector g(n), g2(n), gs(n);
               for (unsigned i = 0; i < n; ++i) {
                  const double jac = start.Trafo().DInt2Ext(i, start.IntParameters()[i]);
                  if (!std::isfinite(jac) || std::abs(jac) == 0.)
                     throw std::domain_error("singular coordinate Jacobian");
                  g(i) = slope[i] * jac;
                  gs(i) = step[i] / std::abs(jac);
                  g2(i) = 2. * up * std::pow(0.36 / gs(i), 2);
               }
               gradient = FunctionGradient(g, g2, gs);
            }
            MinimumState imported(parameters, fit.Error(), gradient, fit.Edm(), searchCalls + 1);
            return FunctionMinimum(MinimumSeed(imported, start.Trafo()), std::vector<MinimumState>{imported}, up);
         }
         if (method == "simplex")
            start = MnSimplex(counted, original, MnStrategy{1})(counted.Remaining() / 2, 0.0001).UserState();
         const double tolerance = method == "tightest" ? 0.0001 : 0.001;
         return MnMigrad(counted, start, MnStrategy{2})(counted.Remaining() / 2, tolerance);
      }();
      result.beforeHesse.emplace(candidate.Seed(), candidate.States(), candidate.Up(),
          candidate.HasReachedCallLimit() ? FunctionMinimum::MnReachedCallLimit :
          candidate.IsAboveMaxEdm() ? FunctionMinimum::MnAboveMaxEdm : FunctionMinimum::MnValid);
      if (!candidate.IsValid() || !std::isfinite(candidate.Fval()) || !std::isfinite(candidate.Edm())) {
         result.candidate = candidate;
         result.reason = "migrad";
         return result;
      }

      MnStrategy hesse{2};
      if (central) {
         hesse.SetHessianCentralFDMixedDerivatives(1);
         hesse.SetHessianForcePosDef(0);
      }
      if (calibrated)
         hesse.SetHessianNCycles(1);
      MnHesse{hesse}(counted, candidate, candidate.NFcn() + counted.Remaining());
      result.candidate = candidate;
      if (!candidate.IsValid() || candidate.UserState().CovarianceStatus() != 3 ||
          !candidate.HasAccurateCovar() || !candidate.HasPosDefCovar() ||
          candidate.HasMadePosDefCovar() || candidate.HesseFailed()) {
         result.reason = "hesse";
         return result;
      }
      if (!(std::isfinite(candidate.Edm()) && candidate.Edm() >= 0. &&
            candidate.Edm() <= std::min(0.002 * up, std::max(fit.Edm(), noise)))) {
         result.reason = "hesse-edm";
         return result;
      }
      const auto &next = candidate.UserState();
      if (next.Precision().Eps() != epsilon || next.VariableParameters() != n) {
         result.reason = "state";
         return result;
      }
      const auto &cov = next.Covariance();

      const auto referenceCov = central ? modelField("expected_covariance", n * n) : std::vector<double>{};
      double maxShift = 0.;
      for (unsigned i = 0; i < n; ++i) {
         const auto ext = original.ExtOfInt(i);
         maxShift = std::max(maxShift, std::abs(next.Value(ext) - p[ext]) / std::sqrt(c(i, i)));
         for (unsigned j = 0; j <= i; ++j) {
            const double expected = referenceCov.empty() ? c(i, j) : referenceCov[i * n + j];
            const double scale = referenceCov.empty() ? std::sqrt(c(i, i) * c(j, j)) :
                     std::sqrt(referenceCov[i * n + i] * referenceCov[j * n + j]);
            if (!(std::abs(cov(i, j) - expected) <= 0.20 * scale + (referenceCov.empty() ? 0.10 * scale : 0.))) {
               result.reason = "covariance-change";
               return result;
            }
         }
      }
      if (!(maxShift >= 0.001 && maxShift <= 0.25)) {
         result.reason = "shift";
         return result;
      }
      if (hasModel) {
         const auto modelPoint = Sequence(PySequence_Fast_GET_ITEM(result.search.get(), 1));
         for (unsigned i = 0; i < n; ++i) {
            const auto ext = next.ExtOfInt(i);
            if (!(std::abs(next.Value(ext) - modelPoint[ext]) <= 0.01 * std::sqrt(c(i, i)))) {
               result.reason = "migrad-model-disagreement";
               return result;
            }
         }
      }
      if (direct ? candidate.Fval() > fit.Fval() + 2. * noise
                            : candidate.Fval() >= fit.Fval() - 0.5 * noise) {
         result.reason = "value";
         return result;
      }
      result.reason = "adopted";
   } catch (const BudgetExhausted &) {
      result.reason = "budget";
   } catch (const std::domain_error &) {
      result.reason = "nonfinite";
   }
   return result;
}
