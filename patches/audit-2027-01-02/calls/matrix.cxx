// Compare every call counter of Minuit2 with the calls that the FCN itself counted.
// One output row per operation. Columns: see Header().
#include <Math/Functor.h>
#include <Math/IFunction.h>
#include <Minuit2/ContoursError.h>
#include <Minuit2/FCNBase.h>
#include <Minuit2/FumiliFCNBase.h>
#include <Minuit2/FumiliMinimizer.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/Minuit2Minimizer.h>
#include <Minuit2/MinosError.h>
#include <Minuit2/MnContours.h>
#include <Minuit2/MnFumiliMinimize.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnMinimize.h>
#include <Minuit2/MnMinos.h>
#include <Minuit2/MnPrint.h>
#include <Minuit2/MnScan.h>
#include <Minuit2/MnSimplex.h>
#include <Minuit2/MnStrategy.h>
#include <Minuit2/MnUserParameterState.h>

#include <cmath>
#include <iostream>
#include <limits>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

namespace {

constexpr double NaN = std::numeric_limits<double>::quiet_NaN();
constexpr double Inf = std::numeric_limits<double>::infinity();

const char *const objectives[] = {"quadratic", "rosenbrock", "flat",  "log-nan", "two-wells",
                                  "infinite",  "rounded",    "kinks", "nan-grad"};
const char *const derivatives[] = {"none", "grad", "grad+g2", "grad+hess", "all"};

template <class T>
T Value(int kind, const std::vector<T> &x)
{
   const std::size_t n = x.size();
   T r = 0;
   for (std::size_t i = 0; i < n; ++i) {
      const T c = T(0.3) * (i + 1);
      const T d = x[i] - c;
      switch (kind) {
      case 0:
      case 8: r += (i + 1) * d * d + (i ? T(0.8) * d * (x[i - 1] - T(0.3) * i) : T(0)); break;
      case 1:
         r += (1 - x[i]) * (1 - x[i]) + (i ? 100 * (x[i] - x[i - 1] * x[i - 1]) * (x[i] - x[i - 1] * x[i - 1]) : T(0));
         break;
      case 2: r += i + 1 < n ? d * d : T(0); break;
      case 3: r += 2 * (x[i] - 3 * std::log(x[i])); break;
      case 4: r += 3 * (x[i] * x[i] - 1) * (x[i] * x[i] - 1) + T(0.4) * x[i]; break;
      case 5: r += x[i] > T(1.2) ? std::numeric_limits<T>::infinity() : d * d; break;
      case 6: r += d * d; break;
      case 7: r += std::abs(d); break;
      }
   }
   if (kind == 6)
      r = std::round(r * 1000) / 1000;
   return r;
}

struct Counts {
   unsigned fcn = 0, grad = 0, g2 = 0, hess = 0, badArg = 0, badValue = 0, badGrad = 0;
};

bool Finite(const std::vector<double> &x)
{
   for (double v : x)
      if (!std::isfinite(v))
         return false;
   return true;
}

// Derivatives from differences in long double. They do not go through the counted call.
long double Diff(int kind, const std::vector<double> &p, std::size_t i, long double h)
{
   std::vector<long double> x(p.begin(), p.end());
   x[i] += h;
   const auto a = Value(kind, x);
   x[i] -= 2 * h;
   return (a - Value(kind, x)) / (2 * h);
}
double Diff2(int kind, const std::vector<double> &p, std::size_t i, std::size_t j)
{
   const long double h = 1e-4L;
   auto q = p;
   q[j] = p[j] + h;
   const auto a = Diff(kind, q, i, h);
   q[j] = p[j] - h;
   return static_cast<double>((a - Diff(kind, q, i, h)) / (2 * h));
}

struct Fcn : FCNBase {
   int kind = 0, deriv = 0;
   mutable Counts c;
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &x) const override
   {
      ++c.fcn;
      c.badArg += !Finite(x);
      const double r = Value(kind, x);
      c.badValue += !std::isfinite(r);
      return r;
   }
   bool HasGradient() const override { return deriv > 0; }
   bool HasG2() const override { return deriv == 2 || deriv == 4; }
   bool HasHessian() const override { return deriv >= 3; }
   std::vector<double> Gradient(const std::vector<double> &x) const override
   {
      ++c.grad;
      std::vector<double> r;
      for (std::size_t i = 0; i < x.size(); ++i)
         r.push_back(kind == 8 && x[0] > 0.4 ? NaN : static_cast<double>(Diff(kind, x, i, 1e-6L)));
      c.badGrad += !Finite(r);
      return r;
   }
   std::vector<double> G2(const std::vector<double> &x) const override
   {
      ++c.g2;
      std::vector<double> r;
      for (std::size_t i = 0; i < x.size(); ++i)
         r.push_back(Diff2(kind, x, i, i));
      return r;
   }
   std::vector<double> Hessian(const std::vector<double> &x) const override
   {
      ++c.hess;
      std::vector<double> r;
      for (std::size_t i = 0; i < x.size(); ++i)
         for (std::size_t j = 0; j < x.size(); ++j)
            r.push_back(Diff2(kind, x, i, j));
      return r;
   }
};

struct FumiliFcn : FumiliFCNBase {
   explicit FumiliFcn(int k, int n) : FumiliFCNBase(n), kind(k) {}
   int kind;
   mutable Counts c;
   double Up() const override { return 1.; }
   double operator()(const std::vector<double> &x) const override
   {
      ++c.fcn;
      return ::Value(kind, x);
   }
   void EvaluateAll(const std::vector<double> &x) override
   {
      ++c.grad;
      SetFCNValue(::Value(kind, x));
      for (std::size_t i = 0; i < x.size(); ++i) {
         Gradient()[i] = static_cast<double>(Diff(kind, x, i, 1e-6L));
         for (std::size_t j = 0; j <= i; ++j)
            Hessian()[j + i * (i + 1) / 2] = Diff2(kind, x, i, j);
      }
   }
};

struct Config {
   int kind, deriv, n, strategy, limits, fixed;
   unsigned maxfcn;
};

const char *const limitNames[] = {"none", "two-sided", "at-limit", "lower"};
const char *const fixedNames[] = {"none", "first", "all"};

MnUserParameterState State(const Config &k)
{
   MnUserParameterState s;
   for (int i = 0; i < k.n; ++i) {
      const std::string name(1, static_cast<char>('a' + i));
      const double start = k.kind == 3 ? 0.5 : k.kind == 4 ? 0.8 : k.kind == 5 ? 1.0 : 0.9;
      switch (k.limits) {
      case 0: s.Add(name, start, 0.2); break;
      case 1: s.Add(name, start, 0.2, k.kind == 3 ? 0. : -5., 10.); break;
      case 2: s.Add(name, start, 0.2, k.kind == 3 ? 0. : 0.1 * (i + 2), start); break;
      case 3:
         s.Add(name, start, 0.2);
         s.SetLowerLimit(name, 0.);
         break;
      }
      if (k.fixed == 2 || (k.fixed == 1 && i == 0))
         s.Fix(name);
   }
   return s;
}

void Header()
{
   std::cout << "op\tcounter\tobjective\tderiv\tn\tstrategy\tlimits\tfixed\tbudget\tfcn\tgrad\tg2\thess\tbad_arg\tbad_value\tbad_grad\t"
                "reported\tok\tvalid\tlimit_flag\tresult\n";
}

// Counters accumulate, so compare the change since the start of the operation.
struct Row {
   const Config &k;
   Counts before;
   const Counts &now;
   template <class C>
   Row(const Config &cfg, const C &c) : k(cfg), before(c), now(c)
   {
   }
   void Print(const char *op, const char *counter, long reported, long expected, bool valid, bool flag,
              const std::string &deriv, double result) const
   {
      std::cout.precision(17);
      std::cout << op << '\t' << counter << '\t' << objectives[k.kind] << '\t' << deriv << '\t' << k.n << '\t'
                << k.strategy << '\t' << limitNames[k.limits] << '\t' << fixedNames[k.fixed] << '\t' << k.maxfcn
                << '\t' << now.fcn - before.fcn << '\t' << now.grad - before.grad << '\t' << now.g2 - before.g2 << '\t'
                << now.hess - before.hess << '\t' << now.badArg - before.badArg << '\t'
                << now.badValue - before.badValue << '\t' << now.badGrad - before.badGrad << '\t' << reported << '\t'
                << (reported == expected) << '\t' << valid << '\t' << flag << '\t' << result << '\n';
   }
   long Fcn() const { return static_cast<long>(now.fcn) - before.fcn; }
};

// MIGRAD, SIMPLEX, SCAN and the combined minimizer: two runs of the same object.
template <class App>
void Application(const char *op, const Config &k)
{
   Fcn fcn;
   fcn.kind = k.kind;
   fcn.deriv = k.deriv;
   App app(fcn, State(k), MnStrategy(k.strategy));
   for (const char *pass : {"", " again"}) {
      if (!app.State().IsValid())
         return;
      Row row(k, fcn.c);
      const auto min = app(k.maxfcn);
      const std::string name = std::string(op) + pass;
      const auto print = [&](const char *counter, long reported, long expected) {
         row.Print(name.c_str(), counter, reported, expected, min.IsValid(), min.HasReachedCallLimit(),
                   derivatives[k.deriv], min.Fval());
      };
      print("FunctionMinimum::NFcn", min.NFcn(), row.Fcn());
      print("MnUserParameterState::NFcn", min.UserState().NFcn(), row.Fcn());
      print("MnApplication::NumOfCalls", app.NumOfCalls(), fcn.c.fcn);
   }
}

void ParameterScan(const Config &k)
{
   Fcn fcn;
   fcn.kind = k.kind;
   MnScan scan(fcn, State(k), MnStrategy(k.strategy));
   Row row(k, fcn.c);
   const auto points = scan.Scan(0, 10);
   row.Print("MnScan::Scan", "MnApplication::NumOfCalls", scan.NumOfCalls(), row.Fcn(), true, false,
             derivatives[k.deriv], points.size());
}

void Hesse(const Config &k)
{
   Fcn fcn;
   fcn.kind = k.kind;
   fcn.deriv = k.deriv;
   const MnHesse hesse{MnStrategy(k.strategy)};
   auto state = State(k);
   for (const char *op : {"HESSE state", "HESSE state again"}) {
      Row row(k, fcn.c);
      state = hesse(fcn, state, k.maxfcn);
      row.Print(op, "MnUserParameterState::NFcn", state.NFcn(), fcn.c.fcn, state.CovarianceStatus() == 3, false,
                derivatives[k.deriv], state.CovarianceStatus());
      if (!state.IsValid())
         return;
   }
}

void AfterFit(const Config &k)
{
   Fcn fcn;
   fcn.kind = k.kind;
   fcn.deriv = k.deriv;
   auto min = MnMigrad(fcn, State(k), MnStrategy(k.strategy))();
   if (!min.IsValid())
      return;
   for (const char *op : {"HESSE minimum", "HESSE minimum again"}) {
      const long start = min.NFcn();
      Row row(k, fcn.c);
      MnHesse{MnStrategy(k.strategy)}(fcn, min, k.maxfcn);
      row.Print(op, "FunctionMinimum::NFcn", min.NFcn() - start, row.Fcn(), min.IsValid(),
                min.Error().HasReachedCallLimit(), derivatives[k.deriv], min.Error().GetStatus());
   }
   if (!min.IsValid())
      return;
   const int free = k.fixed == 2 ? 0 : k.n - k.fixed;
   if (free == 0)
      return;
   const unsigned par = k.fixed;
   const MnMinos minos(fcn, min, MnStrategy(k.strategy));
   {
      Row row(k, fcn.c);
      const auto r = minos.Loval(par, k.maxfcn);
      row.Print("MINOS lower", "MnCross::NFcn", r.NFcn(), row.Fcn(), r.IsValid(), r.AtMaxFcn(), derivatives[k.deriv],
                r.NewMinimum() ? 2 : r.AtLimit());
   }
   {
      Row row(k, fcn.c);
      const auto r = minos.Upval(par, k.maxfcn);
      row.Print("MINOS upper", "MnCross::NFcn", r.NFcn(), row.Fcn(), r.IsValid(), r.AtMaxFcn(), derivatives[k.deriv],
                r.NewMinimum() ? 2 : r.AtLimit());
   }
   {
      Row row(k, fcn.c);
      const auto r = minos.Minos(par, k.maxfcn);
      row.Print("MINOS both", "MinosError::NFcn", r.NFcn(), row.Fcn(), r.IsValid(),
                r.AtLowerMaxFcn() || r.AtUpperMaxFcn(), derivatives[k.deriv], r.Lower());
   }
   if (free < 2 || k.maxfcn != 0) // MnContours takes no limit
      return;
   Row row(k, fcn.c);
   const auto r = MnContours(fcn, min, MnStrategy(k.strategy)).Contour(par, par + 1, 8);
   row.Print(r().size() == 8 ? "contour complete" : "contour failed", "ContoursError::NFcn", r.NFcn(), row.Fcn(),
             r().size() == 8, false, derivatives[k.deriv], r().size());
}

void Fumili(const Config &k)
{
   for (const char *method : {"tr", "ls", "trs"}) {
      FumiliFcn fcn(k.kind, k.n);
      FumiliMinimizer fumili;
      fumili.SetMethod(method);
      Row row(k, fcn.c);
      const auto min = fumili.Minimize(fcn, State(k), MnStrategy(k.strategy), k.maxfcn, 0.1);
      row.Print((std::string("FUMILI ") + method).c_str(), "FunctionMinimum::NFcn", min.NFcn(), row.Fcn(),
                min.IsValid(), min.HasReachedCallLimit(), "fumili", min.Fval());
   }
   FumiliFcn fcn(k.kind, k.n);
   MnFumiliMinimize app(fcn, State(k), MnStrategy(k.strategy));
   for (const char *op : {"FUMILI application", "FUMILI application again"}) {
      Row row(k, fcn.c);
      const auto min = app(k.maxfcn);
      row.Print(op, "MnApplication::NumOfCalls", app.NumOfCalls(), fcn.c.fcn, min.IsValid(), min.HasReachedCallLimit(),
                "fumili", min.Fval());
   }
}

struct WrapperFcn : ROOT::Math::IMultiGradFunction {
   explicit WrapperFcn(const Fcn &f, unsigned n) : fcn(f), dim(n) {}
   const Fcn &fcn;
   unsigned dim;
   unsigned int NDim() const override { return dim; }
   ROOT::Math::IMultiGenFunction *Clone() const override { return new WrapperFcn(*this); }
   double DoEval(const double *x) const override { return fcn({x, x + dim}); }
   void Gradient(const double *x, double *g) const override
   {
      const auto r = fcn.Gradient({x, x + dim});
      std::copy(r.begin(), r.end(), g);
   }
   double DoDerivative(const double *x, unsigned i) const override { return fcn.Gradient({x, x + dim})[i]; }
};

void Wrapper(const Config &k, EMinimizerType type, const char *algorithm)
{
   Fcn fcn;
   fcn.kind = k.kind;
   fcn.deriv = k.deriv;
   const ROOT::Math::Functor plain([&](const double *p) { return fcn(std::vector<double>(p, p + k.n)); }, k.n);
   const WrapperFcn gradient(fcn, k.n);
   Minuit2Minimizer min(type);
   min.SetPrintLevel(-1);
   min.SetStrategy(k.strategy);
   min.SetMaxFunctionCalls(k.maxfcn);
   if (k.deriv)
      min.SetFunction(gradient);
   else
      min.SetFunction(plain);
   const auto state = State(k);
   for (int i = 0; i < k.n; ++i) {
      const auto &p = state.Parameter(i);
      if (p.HasLowerLimit() && p.HasUpperLimit())
         min.SetLimitedVariable(i, p.Name(), p.Value(), p.Error(), p.LowerLimit(), p.UpperLimit());
      else if (p.HasLowerLimit())
         min.SetLowerLimitedVariable(i, p.Name(), p.Value(), p.Error(), p.LowerLimit());
      else
         min.SetVariable(i, p.Name(), p.Value(), p.Error());
      if (p.IsFixed())
         min.FixVariable(i);
   }
   const std::string prefix = std::string("Minimizer ") + algorithm + " ";
   const auto run = [&](const std::string &op, bool fromStart, auto &&f) {
      const long start = fromStart ? 0 : min.NCalls();
      Row row(k, fcn.c);
      const bool ok = f();
      const long reported = static_cast<long>(min.NCalls()) - start;
      row.Print((prefix + op).c_str(), "Minimizer::NCalls", reported, row.Fcn(), ok, min.Status() % 10 == 4,
                k.deriv ? "grad" : "none", min.Status());
      return ok;
   };
   const unsigned par = k.fixed == 1 ? 1 : 0;
   const int free = k.fixed == 2 ? 0 : k.n - k.fixed;
   if (k.maxfcn == 0)
      run("Hesse before Minimize", false, [&] { return min.Hesse(); });
   bool ok = run("Minimize", true, [&] { return min.Minimize(); });
   run("Hesse", false, [&] { return min.Hesse(); });
   if (ok && free > 0) {
      double lo, up;
      run("GetMinosError", false, [&] { return min.GetMinosError(par, lo, up); });
   }
   if (min.Status() == 0 && free > 1) {
      double x[8], y[8];
      unsigned np = 8;
      run("Contour", false, [&] { return min.Contour(par, par + 1, np, x, y); });
   }
   if (free > 0) {
      double x[8], y[8];
      unsigned np = 8;
      run("Scan", false, [&] { return min.Scan(par, np, x, y, 0.2, 0.8); });
   }
   run("Minimize again", true, [&] { return min.Minimize(); });
}

} // namespace

int main(int argc, char **)
{
   const bool all = argc > 1;
   MnPrint::SetGlobalLevel(-1);
   Header();
   for (int kind = 0; kind < 9; ++kind)
      for (int n : {1, 2, 3})
         for (int strategy : {0, 1, 2})
            for (int limits : {0, 1, 2, 3})
               for (int fixed : {0, 1, 2}) {
                  if (kind == 1 && n == 1)
                     continue;
                  for (unsigned maxfcn : {0u, 1u, 12u, 40u}) {
                     for (int deriv = 0; deriv < 5; ++deriv) {
                        const Config k{kind, deriv, n, strategy, limits, fixed, maxfcn};
                        if (kind == 8 && deriv == 0)
                           continue;
                        Application<MnMigrad>("MIGRAD", k);
                        // The SIMPLEX of the combined minimizer reads step sizes that an analytical
                        // G2 or Hessian does not set, which is out of bounds without the fix.
                        if (deriv < 2 || all)
                           Application<MnMinimize>("COMBINED", k);
                        Hesse(k);
                        AfterFit(k);
                        if (deriv < 2) {
                           Wrapper(k, kMigrad, "Migrad");
                           Wrapper(k, kCombined, "Combined");
                        }
                     }
                     const Config k{kind, 0, n, strategy, limits, fixed, maxfcn};
                     if (kind == 8)
                        continue;
                     Application<MnSimplex>("SIMPLEX", k);
                     Application<MnScan>("SCAN", k);
                     Wrapper(k, kSimplex, "Simplex");
                     if (maxfcn == 0)
                        ParameterScan(k);
                     if (kind != 5)
                        Fumili(k);
                  }
               }
}
