#include <Fit/Fitter.h>
#include <Fit/LogLikelihoodFCN.h>
#include <Fit/UnBinData.h>
#include <Math/IParamFunction.h>

#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <string>

namespace {

class LinearIntensity : public ROOT::Math::IParamMultiGradFunction {
public:
   explicit LinearIntensity(double centre) : fCentre(centre) {}
   LinearIntensity *Clone() const override { return new LinearIntensity(*this); }
   unsigned int NDim() const override { return 1; }
   unsigned int NPar() const override { return fParameters.size(); }
   const double *Parameters() const override { return fParameters.data(); }
   void SetParameters(const double *p) override { fParameters = {p[0], p[1]}; }

private:
   double DoEvalPar(const double *point, const double *p) const override
   {
      return p[0] + p[1] * (*point - fCentre);
   }
   double DoParameterDerivative(const double *point, const double *, unsigned int i) const override
   {
      return i == 0 ? 1. : *point - fCentre;
   }
   const double fCentre;
   std::array<double, 2> fParameters{1., 0.};
};

void CompareObjectives()
{
   const double points[]{0.12, 0.33, 0.69, 0.94};
   const ROOT::Fit::DataRange range(0., 1.);
   struct Sample {
      const char *name;
      double weights[4];
   };
   const Sample samples[]{
      {"unit", {1., 1., 1., 1.}},
      {"fractional", {2., 0.5, 0., 1.5}},
      {"signed-positive", {2., -1., 0., 1.5}},
      {"signed-negative", {-0.5, -2., 0., 1.5}},
      {"signed-zero", {2., -1., 0., -1.}},
      {"all-zero", {0., 0., 0., 0.}},
   };
   const std::array<double, 2> parameters[]{{1.7, 0.}, {1., 0.4}, {1.7, -0.4}};
   for (double centre : {0., 0.5}) {
      for (const Sample &sample : samples) {
         const LinearIntensity model(centre);
         const ROOT::Fit::UnBinData data(4, points, sample.weights, range, true);
         double sumW = 0., sumW2 = 0.;
         for (double weight : sample.weights) {
            sumW += weight;
            sumW2 += weight * weight;
         }
         for (bool extended : {false, true}) {
            for (int mode : {0, 1, 2, 3}) {
               const ROOT::Fit::LogLikelihoodGradFunction objective(data, model, mode, extended);
               for (auto p : parameters) {
                  double expected = 0.;
                  double expectedGradient[2]{};
                  for (unsigned i = 0; i < data.Size(); ++i) {
                     const double w = sample.weights[i];
                     const double effective = mode == 0 ? 1. : mode == 2 ? w * w : w;
                     const double offset = points[i] - centre;
                     const double lambda = p[0] + p[1] * offset;
                     expected -= effective * std::log(lambda);
                     expectedGradient[0] -= effective / lambda;
                     expectedGradient[1] -= effective * offset / lambda;
                  }
                  if (extended) {
                     const double rateScale = mode != 2 ? 1. : sumW == 0. ?
                        std::numeric_limits<double>::quiet_NaN() : sumW2 / sumW;
                     expected += rateScale * (p[0] + p[1] * (0.5 - centre));
                     expectedGradient[0] += rateScale;
                     expectedGradient[1] += rateScale * (0.5 - centre);
                  }
                  double gradient[2];
                  objective.Gradient(p.data(), gradient);
                  const double actual = objective(p.data());
                  std::cout << "objective," << sample.name << ',' << centre << ',' << extended << ',' << mode << ','
                            << p[0] << ',' << p[1] << ',' << expected << ',' << actual << '\n';
                  for (unsigned i = 0; i < 2; ++i) {
                     auto lower = p;
                     auto upper = p;
                     lower[i] -= 1.e-5;
                     upper[i] += 1.e-5;
                     const double difference = (objective(upper.data()) - objective(lower.data())) /
                                               (upper[i] - lower[i]);
                     std::cout << "gradient," << sample.name << ',' << centre << ',' << extended << ',' << mode << ','
                               << p[0] << ',' << p[1] << ',' << i << ',' << expectedGradient[i] << ','
                               << difference << ',' << gradient[i] << '\n';
                  }
               }
            }
         }
      }
   }
}

class Gaussian : public ROOT::Math::IParamMultiGradFunction {
public:
   Gaussian *Clone() const override { return new Gaussian(*this); }
   unsigned int NDim() const override { return 1; }
   unsigned int NPar() const override { return 1; }
   const double *Parameters() const override { return &fMean; }
   void SetParameters(const double *p) override { fMean = *p; }

private:
   double DoEvalPar(const double *point, const double *p) const override
   {
      const double z = *point - *p;
      return 0.3989422804014327 * std::exp(-0.5 * z * z);
   }
   double DoParameterDerivative(const double *point, const double *p, unsigned int) const override
   {
      return (*point - *p) * DoEvalPar(point, p);
   }
   double fMean = 0.;
};

void CompareFits(int strategyOverride)
{
   for (unsigned trial = 0; trial < 120; ++trial) {
      double points[6], weights[6], sumW = 0., sumW2 = 0., sumWX = 0.;
      for (unsigned i = 0; i < 6; ++i) {
         points[i] = (1 + (trial * (19 + 3 * i) + 11 * i) % 97) / 100.;
         weights[i] = ((trial + 3 * i) % 13 + 1) / 5.;
         if (trial % 4 == 0 && i < 3)
            weights[i] = i == 0 ? -weights[i] / 3. : 0.;
         sumW += weights[i];
         sumW2 += weights[i] * weights[i];
         sumWX += weights[i] * points[i];
      }
      const ROOT::Fit::DataRange range(0., 1.);
      const ROOT::Fit::UnBinData data(6, points, weights, range, true);
      for (bool extended : {false, true}) {
         for (bool useWeights : {false, true}) {
            ROOT::Fit::Fitter fitter;
            auto &config = fitter.Config();
            config.SetMinimizer("Minuit2");
            config.SetWeightCorrection(useWeights);
            config.MinimizerOptions().SetPrintLevel(-1);
            config.MinimizerOptions().SetTolerance(1.e-4);
            config.MinimizerOptions().SetStrategy(strategyOverride < 0 ? trial % 3 : strategyOverride);
            const Gaussian pdf;
            const LinearIntensity intensity(0.5);
            if (extended) {
               fitter.SetFunction(intensity, false);
               config.ParSettings(0).SetValue(2. + trial % 7);
               config.ParSettings(0).SetLowerLimit(0.001);
               config.ParSettings(1).Fix();
            } else {
               fitter.SetFunction(pdf, true);
               config.ParSettings(0).SetValue(-0.5 + 0.5 * (trial % 5));
            }
            const bool success = fitter.LikelihoodFit(data, extended);
            double total = useWeights ? sumW : 6.;
            double weightedX = sumWX;
            if (!useWeights) {
               weightedX = 0.;
               for (double point : points)
                  weightedX += point;
            }
            const double expected = extended ? total : weightedX / total;
            const double variance = useWeights ? (extended ? sumW2 : sumW2 / (sumW * sumW)) :
                                                 (extended ? total : 1. / total);
            const auto &result = fitter.Result();
            std::cout << "fit," << trial << ',' << extended << ',' << useWeights << ',' << success << ','
                      << result.IsValid() << ',' << expected << ',' << result.Parameter(0) << ','
                      << variance << ',' << result.CovMatrix(0, 0) << '\n';
         }
      }
   }
}

} // namespace

int main(int argc, char **argv)
{
   std::cout << std::setprecision(17);
   CompareObjectives();
   CompareFits(argc > 1 ? std::stoi(argv[1]) : -1);
}
