// The same small examples with plain Minuit2 and with ROOT's Minuit2Minimizer.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/Minuit2Minimizer.h"
#include "Minuit2/MnContours.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnParameterScan.h"
#include "Minuit2/MnScan.h"
#include "Minuit2/MnSimplex.h"
#include "Math/Functor.h"
#include "Math/MinimizerOptions.h"
#include <cmath>
#include <functional>
#include <iostream>
using namespace ROOT::Minuit2;
using V = std::vector<double>;
struct F : FCNBase {
   std::function<double(const V &)> f; double up = 1; mutable int n = 0;
   F(std::function<double(const V &)> g) : f(g) {}
   double operator()(const V &x) const override { ++n; return f(x); }
   double Up() const override { return up; }
   void SetErrorDef(double u) override { up = u; }
};
double rosen(const V &x) { double a = 1 - x[0], b = x[1] - x[0] * x[0]; return a * a + 100 * b * b; }
double corr(const V &x) { double a = x[0] - x[1], b = x[0] + x[1] - 4; return 50 * a * a + b * b; }
double f3(const V &x) { double a = 1 - x[0], b = x[1] - x[0] * x[0], c = x[2] - x[0] * x[1], d = x[3] - x[2]; return a * a + 100 * b * b + c * c + .1 * std::pow(x[2], 4) + d * d + .1 * std::pow(d, 4); }
double two(const V &x) { double a = x[0] * x[0] - 1; return a * a + 0.3 * x[0] + x[1] * x[1]; }
#define P(...) print(__VA_ARGS__)
template <class... T> void print(T... t) { ((std::cout << t << ' '), ...); std::cout << '\n'; }

int main()
{
   std::cout.precision(8);
   MnPrint::SetGlobalLevel(-1);
   P("## scan, plain");
   { F f(corr); MnUserParameters u; u.Add("x", 0, .1, -5, 5); u.Add("y", 0, .1, -5, 5);
     MnScan s(f, u); auto m = s(); P("MnScan", m.UserState().Value(0u), m.UserState().Value(1u), "fval", m.Fval(), "edm", m.Edm(), "valid", m.IsValid(), "hascov", m.HasCovariance(), "calls", f.n);
     f.n = 0; MnScan s2(f, u); s2(5); P("MnScan maxfcn=5 calls", f.n);
     MnParameterScan ps(f, u); f.n = 0; auto r = ps(0, 11, 0, 1); P("points", r.size(), "calls", f.n, "first", r[0].first, "last", r.back().first);
     r = ps(0, 11, 0, 0); P("low=high=0 means +-2 errors:", r[1].first, r.back().first);
     r = ps(0, 11, 1, -1); P("low>high:", r.size(), "point"); }
   P("## MnStrategy storage level");
   for (int l : {0, 1}) { F f(rosen); MnUserParameters u; u.Add("x", -1, .1); u.Add("y", 2, .1); MnStrategy st(1); st.SetStorageLevel(l);
     MnMigrad mi(f, u, st); auto m = mi(); int full = 0; for (auto &s : m.States()) full += s.HasParameters() && s.Vec().size(); P("MnStrategy level", l, "states", m.States().size(), "with parameters", full);
     MnMigrad mj(f, u, MnStrategy(1)); mj.Minimizer().Builder().SetStorageLevel(l); auto k = mj(); full = 0; for (auto &s : k.States()) full += s.IsValid(); P("Builder level", l, "states", k.States().size(), "valid", full); }
   P("## defaults");
   { Minuit2Minimizer m; P("Minuit2Minimizer strategy", m.Strategy(), "tol", m.Tolerance(), "maxcalls", m.MaxFunctionCalls(), "errordef", m.ErrorDef(), "precision", m.Precision(), "algo", ROOT::Math::MinimizerOptions::DefaultMinimizerAlgo()); }
   for (auto algo : {"Migrad", "Simplex", "Minimize", "Scan"}) for (double tol : {0.01, 0.1}) {
     int n = 0; ROOT::Math::Functor fu([&](const double *p) { ++n; return rosen({p[0], p[1]}); }, 2);
     Minuit2Minimizer m(algo); m.SetPrintLevel(-1); m.SetTolerance(tol); m.SetFunction(fu); m.SetVariable(0, "x", -1, .1); m.SetVariable(1, "y", 2, .1);
     bool ok = m.Minimize(); P(algo, "tol", tol, "ok", ok, "status", m.Status(), "min", m.MinValue(), "edm", m.Edm(), "NCalls", m.NCalls(), "true", n, "cov", m.CovMatrixStatus(), "states", "err", m.Errors()[0]);
   }
   { F f(rosen); MnUserParameters u; u.Add("x", -1, .1); u.Add("y", 2, .1); MnMigrad mi(f, u); auto m = mi(); P("plain Migrad fval", m.Fval(), "NFcn", m.NFcn(), "true", f.n, "covstatus", m.UserState().CovarianceStatus());
     auto m2 = mi(); P("again on the same MnMigrad: NFcn", m2.NFcn(), "NumOfCalls", mi.NumOfCalls(), "true", f.n);
     f.n = 0; MnHesse h; h(f, m2); P("hesse: NFcn", m2.NFcn(), "hesse made", f.n);
     f.n = 0; MnMinos mn(f, m2); auto e = mn.Minos(0); P("minos: NFcn", e.NFcn(), "true", f.n, "FunctionMinimum.NFcn", m2.NFcn()); }
   P("## strategy of MINOS in Minuit2Minimizer");
   for (int s : {0, 1, 2}) { int n = 0; ROOT::Math::Functor fu([&](const double *p) { ++n; return f3({p[0], p[1], p[2], p[3]}); }, 4);
     Minuit2Minimizer m; m.SetPrintLevel(-1); m.SetStrategy(1); m.SetFunction(fu); for (int i = 0; i < 4; ++i) m.SetVariable(i, "p" + std::to_string(i), .5, .1); m.Minimize(); m.SetStrategy(s); n = 0; double lo, up; m.GetMinosError(0, lo, up);
     F f(f3); MnUserParameters u; for (int i = 0; i < 4; ++i) u.Add("p" + std::to_string(i), .5, .1); MnMigrad mi(f, u); auto mm = mi(0, .01); f.n = 0; MnMinos mn(f, mm, MnStrategy(s)); auto e = mn.Minos(0, 0, .01);
     P("strategy", s, "Minuit2Minimizer calls", n, lo, up, " MnMinos(strategy) calls", f.n, e.Lower(), e.Upper()); }
   P("## failed MINOS side / new minimum");
   { int n = 0; ROOT::Math::Functor fu([&](const double *p) { ++n; return two({p[0], p[1]}); }, 2); Minuit2Minimizer m; m.SetPrintLevel(-1); m.SetFunction(fu); m.SetVariable(0, "x", 1, .1); m.SetVariable(1, "y", 0, .1); m.Minimize(); P("x before", m.X()[0]);
     double lo, up; bool ok = m.GetMinosError(0, lo, up); P("ok", ok, "x after", m.X()[0], lo, up, "status", m.MinosStatus()); }
   P("## errors of a fixed parameter, of a limited one");
   { ROOT::Math::Functor fu([&](const double *p) { return (p[0] - 1) * (p[0] - 1) + (p[1] - .05) * (p[1] - .05); }, 2); Minuit2Minimizer m; m.SetPrintLevel(-1); m.SetFunction(fu); m.SetFixedVariable(0, "x", 1); m.SetLimitedVariable(1, "y", 1, .1, 0, 10); m.Minimize(); m.Hesse(); P("fixed", m.Errors()[0], "limited", m.Errors()[1], "sqrt cov", std::sqrt(m.CovMatrix(1, 1))); }
   P("## tolerance in MnContours is fixed; hesse failure");
   { F f([](const V &x) { return (x[0] - 1) * (x[0] - 1); }); MnUserParameters u; u.Add("x", 0, .1); u.Add("unused", 0, .1); MnMigrad mi(f, u); auto m = mi(); P("valid", m.IsValid(), "covstatus", m.UserState().CovarianceStatus(), "made posdef", m.HasMadePosDefCovar(), "hessefailed", m.HesseFailed(), "err", m.UserState().Error(1u)); }
}
