#include <Fit/LogLikelihoodFCN.h>
#include <Fit/UnBinData.h>
#include <Math/IParamFunction.h>
#include <Math/WrappedParamFunction.h>
#include <Minuit2/FumiliFCNAdapter.h>
#include <Minuit2/MnPrint.h>

#include <cmath>
#include <iostream>
#include <limits>

namespace {

using Likelihood = ROOT::Fit::LogLikelihoodFunction;

class SmallProbability : public ROOT::Math::IParamMultiGradFunction {
public:
   SmallProbability *Clone() const override { return new SmallProbability(*this); }
   unsigned int NDim() const override { return 1; }
   unsigned int NPar() const override { return 1; }
   const double *Parameters() const override { return &fTilt; }
   void SetParameters(const double *p) override { fTilt = *p; }

private:
   double DoEvalPar(const double *x, const double *p) const override
   {
      const double probability = 1.e-308 * (1. + *p);
      return *x < 0.5 ? 2. * probability : 2. * (1. - probability);
   }
   double DoParameterDerivative(const double *x, const double *, unsigned int) const override
   {
      return *x < 0.5 ? 2.e-308 : -2.e-308;
   }
   double fTilt = 0.;
};

double TiltedGaussianIntensity(const double *x, const double *tilt)
{
   return 0.3989422804014327 * std::exp(-0.5 * *x * *x + *tilt * *x);
}

double GaussianWithExcludedPoint(const double *x, const double *mean)
{
   if (*x == 2000.)
      return std::numeric_limits<double>::quiet_NaN();
   const double z = *x - *mean;
   return 0.3989422804014327 * std::exp(-0.5 * z * z);
}

} // namespace

int main()
{
   ROOT::Minuit2::MnPrint::SetGlobalLevel(-1);

   const SmallProbability smallModel;
   const double x[]{0.25, 0.75}, weights[]{2., 1.};
   const ROOT::Fit::UnBinData smallData(2, x, weights, true);
   using GradLikelihood = ROOT::Fit::LogLikelihoodGradFunction;
   const GradLikelihood small(smallData, smallModel, 1);
   ROOT::Minuit2::FumiliFCNAdapter<GradLikelihood::BaseObjFunction> adapter(small, 1, 0.5);
   const ROOT::Minuit2::FumiliFCNBase &derivatives = adapter;
   adapter.EvaluateAll({0.});
   const double lo = -1.e-4, hi = 1.e-4;
   std::cout << "below log continuation threshold: objective gradient=" << (small(&hi) - small(&lo)) / (hi - lo)
             << " Fumili gradient=" << derivatives.Gradient()[0] << '\n';

   const ROOT::Math::WrappedParamFunction excludedModel(&GaussianWithExcludedPoint, 1, 1);
   const double excludedX[]{2000., 0., 2.}, excludedWeights[]{0., 25., 1.};
   const ROOT::Fit::UnBinData excludedData(3, excludedX, excludedWeights, true);
   const Likelihood excluded(excludedData, excludedModel, 1);
   const double start = 1.;
   std::cout << "zero-weight NaN PDF: finite objective=" << std::isfinite(excluded(&start)) << '\n';

   const ROOT::Math::WrappedParamFunction intensity(&TiltedGaussianIntensity, 1, 1);
   const double extendedX[]{-1., 1.};
   const ROOT::Fit::UnBinData extendedData(2, extendedX, weights, ROOT::Fit::DataRange(-8., 8.), true);
   const Likelihood extended(extendedData, intensity, 2, true);
   std::cout << "extended squared mode: finite objective=" << std::isfinite(extended(&start)) << '\n';
}
