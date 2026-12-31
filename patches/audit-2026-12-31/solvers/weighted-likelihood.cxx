#include <Fit/LogLikelihoodFCN.h>
#include <Fit/UnBinData.h>
#include <Math/IParamFunction.h>
#include <Math/WrappedParamFunction.h>
#include <Minuit2/FumiliFCNAdapter.h>
#include <Minuit2/Minuit2Minimizer.h>
#include <Minuit2/MnPrint.h>

#include <cmath>
#include <iomanip>
#include <iostream>

using namespace ROOT::Minuit2;

namespace {

double Gaussian(const double *x, const double *mean)
{
   const double z = *x - *mean;
   return 0.3989422804014327 * std::exp(-0.5 * z * z);
}

double Exponential(const double *x, const double *rate)
{
   return *rate * std::exp(-*rate * *x);
}

class GaussianWithGradient : public ROOT::Math::IParamMultiGradFunction {
public:
   GaussianWithGradient *Clone() const override { return new GaussianWithGradient(*this); }
   unsigned int NDim() const override { return 1; }
   unsigned int NPar() const override { return 1; }
   const double *Parameters() const override { return &mean; }
   void SetParameters(const double *p) override { mean = *p; }

private:
   double DoEvalPar(const double *x, const double *p) const override { return Gaussian(x, p); }
   double DoParameterDerivative(const double *x, const double *p, unsigned int) const override
   {
      return (*x - *p) * Gaussian(x, p);
   }
   double mean = 1.;
};

template <class Likelihood>
void Inspect(const Likelihood &likelihood, bool hasGradient, bool exponential, double exact)
{
   const double start = 1., step = 1.e-4, lo = start - step, hi = start + step;
   FumiliFCNAdapter<typename Likelihood::BaseObjFunction> adapted(likelihood, 1, 0.5);
   const FumiliFCNBase &derivatives = adapted;
   adapted.EvaluateAll({start});
   std::cout << " exact=" << exact << " numerical objective gradient=" << (likelihood(&hi) - likelihood(&lo)) / (2. * step)
             << " FUMILI gradient=" << derivatives.Gradient()[0];
   if (hasGradient) {
      double analytic = 0.;
      likelihood.Gradient(&start, &analytic);
      std::cout << " MathCore gradient=" << analytic;
   }
   std::cout << '\n';
   for (const char *method : {"Migrad", "Fumili"}) {
      Minuit2Minimizer minimizer(method);
      minimizer.SetPrintLevel(-1);
      minimizer.SetFunction(likelihood);
      if (exponential)
         minimizer.SetLowerLimitedVariable(0, "rate", start, 0.1, 0.);
      else
         minimizer.SetVariable(0, "mean", start, 0.1);
      minimizer.SetErrorDef(0.5);
      const bool valid = minimizer.Minimize();
      std::cout << "  " << method << " valid=" << valid << " x=" << minimizer.X()[0]
                << " gap/Up=" << (minimizer.MinValue() - likelihood(&exact)) / 0.5
                << " edm=" << minimizer.Edm() << " calls=" << minimizer.NCalls() << '\n';
   }
}

} // namespace

int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(12);
   for (const bool exponential : {false, true}) {
      const ROOT::Math::WrappedParamFunction model(exponential ? &Exponential : &Gaussian, 1, 1);
      const double x0 = exponential ? 0.5 : 0.;
      const double x1 = exponential ? 1.5 : 2.;
      for (const bool replicated : {false, true}) {
         for (const unsigned int weight : {1, 3, 25}) {
            ROOT::Fit::UnBinData data(replicated ? weight + 1 : 2, replicated ? 1 : 2, !replicated);
            if (replicated) {
               for (unsigned int i = 0; i < weight; ++i)
                  data.Add(x0);
               data.Add(x1);
            } else {
               data.Add(&x0, weight);
               data.Add(&x1, 1.);
            }
            const double weightedMean = (weight * x0 + x1) / (weight + 1.);
            const double exact = exponential ? 1. / weightedMean : weightedMean;
            const ROOT::Fit::LogLikelihoodFunction likelihood(data, model, replicated ? 0 : 1);
            const auto distribution = exponential ? "exponential" : "Gaussian";
            std::cout << distribution << " replicated=" << replicated << " weight=" << weight;
            Inspect(likelihood, false, exponential, exact);

            if (!exponential && weight == 3) {
               const GaussianWithGradient analytic;
               const ROOT::Fit::LogLikelihoodGradFunction gradLikelihood(data, analytic, replicated ? 0 : 1);
               std::cout << "Gaussian with analytic gradient replicated=" << replicated << " weight=" << weight;
               Inspect(gradLikelihood, true, false, exact);
            }
         }
      }
   }
}
