#include <Fit/BinData.h>
#include <Fit/Chi2FCN.h>
#include <Fit/Fitter.h>
#include <Fit/PoissonLikelihoodFCN.h>
#include <Math/IParamFunction.h>
#include <Minuit2/FumiliFCNAdapter.h>
#include <Minuit2/FumiliMinimizer.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnUserParameters.h>

#include <cmath>
#include <iomanip>
#include <iostream>

namespace {

class Constant final : public ROOT::Math::IParamMultiGradFunction {
public:
   explicit Constant(double start) : fValue(start) {}
   Constant *Clone() const override { return new Constant(*this); }
   unsigned int NDim() const override { return 1; }
   unsigned int NPar() const override { return 1; }
   const double *Parameters() const override { return &fValue; }
   void SetParameters(const double *p) override { fValue = *p; }
   bool HasParameterHessian() const override { return true; }
   bool ParameterHessian(const double *, const double *, double *h) const override
   {
      *h = 0.;
      return true;
   }

private:
   double DoEvalPar(const double *, const double *p) const override { return p ? *p : fValue; }
   double DoParameterDerivative(const double *, const double *, unsigned int) const override { return 1.; }
   double fValue;
};

using namespace ROOT::Minuit2;
template <class Objective>
void Compare(const char *name, const Objective &objective, const ROOT::Fit::BinData &data, const Constant &model,
             double minimum, double expectedGradient, bool likelihood)
{
   const double start = *model.Parameters();
   const double upper = start + 1.e-5;
   const double lower = start - 1.e-5;
   FumiliFCNAdapter<ROOT::Math::FitMethodGradFunction> adapter(objective, 1, likelihood ? 0.5 : 1.);
   adapter.EvaluateAll({start});
   const double supplied = static_cast<const FumiliFCNBase &>(adapter).Gradient()[0];
   const double finiteDifference = (objective(&upper) - objective(&lower)) / (upper - lower);
   MnUserParameters p;
   p.Add("level", start, 0.2);
   p.SetLowerLimit(0, 0.01);
   const auto direct = FumiliMinimizer().Minimize(adapter, p, MnStrategy{1}, 1000, 0.1);
   std::cout << name << " start=" << start << " exact=" << minimum << " score=" << expectedGradient
             << " finite-difference=" << finiteDifference << " supplied=" << supplied
             << " direct-valid=" << direct.IsValid() << " direct-x=" << direct.UserState().Value(0)
             << " direct-gap=" << direct.Fval() - objective(&minimum) << " direct-calls=" << direct.NFcn() << '\n';
   for (const char *method : {"Migrad", "Fumili"}) {
      for (unsigned strategy : {0, 1, 2}) {
         ROOT::Fit::Fitter fitter;
         fitter.SetFunction(model, true);
         fitter.Config().SetMinimizer("Minuit2", method);
         fitter.Config().ParSettings(0).SetLowerLimit(0.01);
         fitter.Config().MinimizerOptions().SetStrategy(strategy);
         fitter.Config().MinimizerOptions().SetTolerance(0.1);
         auto fitted = likelihood ? fitter.LikelihoodFit(data) : fitter.Fit(data);
         const auto &r = fitter.Result();
         std::cout << name << " " << method << " strategy=" << strategy << " fit=" << fitted
                   << " valid=" << r.IsValid() << " x=" << r.Parameter(0)
                   << " gap=" << r.MinFcnValue() - objective(&minimum) << " calls=" << r.NCalls() << '\n';
      }
   }
}

} // namespace

int main()
{
   std::cout << std::setprecision(16);
   ROOT::Fit::BinData pearson(2, 1, ROOT::Fit::BinData::kValueError);
   pearson.Add(0.5, 1., 1.);
   pearson.Add(1.5, 9., 3.);
   pearson.Opt().fExpErrors = true;
   const Constant pearsonModel(5.);
   const ROOT::Fit::Chi2GradFunction pearsonObjective(pearson, pearsonModel);
   Compare("pearson", pearsonObjective, pearson, pearsonModel, std::sqrt(41.), 2. - 82. / 25., false);

   for (bool normalized : {true, false}) {
      ROOT::Fit::BinData poisson(2, 1, ROOT::Fit::BinData::kValueError);
      double hi = 2.;
      poisson.Add(0., 20., std::sqrt(20.));
      poisson.AddBinUpEdge(&hi);
      hi = 10.;
      poisson.Add(2., 1., 1.);
      poisson.AddBinUpEdge(&hi);
      poisson.Opt().fBinVolume = true;
      poisson.Opt().fNormBinVolume = normalized;
      const double scale = normalized ? 1. / poisson.RefVolume() : 1.;
      const double optimum = 21. / (10. * scale);
      const double start = 24. / 17.;
      const Constant poissonModel(start);
      const ROOT::Fit::PoissonLLGradFunction objective(poisson, poissonModel);
      Compare(normalized ? "poisson-relative" : "poisson-absolute", objective, poisson, poissonModel,
              optimum, 10. * scale - 21. / start, true);
   }
}
