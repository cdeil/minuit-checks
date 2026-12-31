#include <Fit/LogLikelihoodFCN.h>
#include <Fit/UnBinData.h>
#include <Math/WrappedParamFunction.h>
#include <Minuit2/FumiliFCNAdapter.h>
#include <Minuit2/Minuit2Minimizer.h>
#include <Minuit2/MnPrint.h>

#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <random>
#include <vector>

namespace {

using Likelihood = ROOT::Fit::LogLikelihoodFunction;
using Parameters = std::array<double, 2>;

constexpr double correlation = 0.6;
constexpr unsigned int observations = 8;

double Gaussian(const double *x, const double *p)
{
   const double z = x[0] - p[0];
   return 0.3989422804014327 * std::exp(-0.5 * z * z);
}

double Exponential(const double *x, const double *p)
{
   return p[0] * std::exp(-p[0] * x[0]);
}

double BivariateGaussian(const double *x, const double *p)
{
   const double z = x[0] - p[0];
   const double t = (x[1] - p[1]) - correlation * z;
   return 0.1591549430918953 * std::exp(-0.5 * (z * z + t * t));
}

Parameters Score(int model, double x, double y, const Parameters &p)
{
   if (model == 1)
      return {1. / p[0] - x, 0.};
   const double z = x - p[0];
   if (model == 0)
      return {z, 0.};
   const double t = y - p[1] - correlation * z;
   return {z - correlation * t, t};
}

using Sample = std::array<double, observations>;

void Inspect(int model, unsigned int trial, int mode, int strategy, bool replicated, const Sample &x, const Sample &y,
             const Sample &weights, const ROOT::Fit::UnBinData &data, const Parameters &start, const Parameters &exact,
             double sumWeight)
{
   const unsigned int dim = model == 2 ? 2 : 1;
   const ROOT::Math::WrappedParamFunction pdf(model == 2   ? BivariateGaussian
                                              : model == 1 ? Exponential
                                                           : Gaussian,
                                              dim, dim);
   const Likelihood objective(data, pdf, replicated ? 0 : mode);
   ROOT::Minuit2::FumiliFCNAdapter<Likelihood::BaseObjFunction> adapter(objective, dim, 0.5);
   const ROOT::Minuit2::FumiliFCNBase &derivatives = adapter;
   adapter.EvaluateAll({start.begin(), start.begin() + dim});

   Parameters expectedGradient{};
   std::array<double, 3> expectedHessian{};
   for (unsigned int i = 0; i < observations; ++i) {
      const Parameters score = Score(model, x[i], y[i], start);
      const double weight = mode <= 0 ? 1. : mode == 2 ? weights[i] * weights[i] : weights[i];
      for (unsigned int j = 0; j < dim; ++j) {
         expectedGradient[j] -= weight * score[j];
         for (unsigned int k = j; k < dim; ++k)
            expectedHessian[j + k * (k + 1) / 2] += weight * score[j] * score[k];
      }
   }

   double gradientError = 0., hessianError = 0., numericalError = 0.;
   for (unsigned int j = 0; j < dim; ++j) {
      const double step = 1.e-5;
      auto lo = start, hi = start;
      lo[j] -= step;
      hi[j] += step;
      const double numerical = (objective(hi.data()) - objective(lo.data())) / (2. * step);
      numericalError = std::max(numericalError, std::abs(numerical - expectedGradient[j]));
      gradientError = std::max(gradientError, std::abs(derivatives.Gradient()[j] - expectedGradient[j]));
      for (unsigned int k = j; k < dim; ++k)
         hessianError =
            std::max(hessianError, std::abs(derivatives.Hessian(j, k) - expectedHessian[j + k * (k + 1) / 2]));
   }

   ROOT::Minuit2::Minuit2Minimizer minimizer("Fumili");
   minimizer.SetPrintLevel(-1);
   minimizer.SetStrategy(strategy);
   minimizer.SetErrorDef(0.5);
   minimizer.SetFunction(objective);
   if (model == 1)
      minimizer.SetLowerLimitedVariable(0, "rate", start[0], 0.1, 0.);
   else
      minimizer.SetVariable(0, "mean_x", start[0], 0.1);
   if (dim == 2)
      minimizer.SetVariable(1, "mean_y", start[1], 0.1);
   const bool valid = minimizer.Minimize();
   const double gap = 2. * (minimizer.MinValue() - objective(exact.data()));
   std::cout << model << ',' << trial << ',' << mode << ',' << strategy << ',' << replicated << ',' << valid << ','
             << gap << ',' << minimizer.X()[0] << ',' << (dim == 2 ? minimizer.X()[1] : 0.) << ',' << minimizer.NCalls()
             << ',' << minimizer.Edm() << ',' << numericalError / sumWeight << ',' << gradientError / sumWeight << ','
             << hessianError / sumWeight << '\n';
}

} // namespace

int main()
{
   ROOT::Minuit2::MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   std::cout
      << "model,trial,mode,strategy,replicated,valid,gap,x,y,calls,edm,numerical_error,score_error,curvature_error\n";
   std::mt19937 random(4318);
   auto draw = [&]() { return (random() >> 8) * 0x1p-24; };
   for (int model = 0; model < 3; ++model) {
      for (unsigned int trial = 0; trial < 48; ++trial) {
         Sample x{}, y{};
         for (unsigned int i = 0; i < observations; ++i) {
            x[i] = 0.25 + 2. * draw();
            y[i] = 4. * draw() - 2.;
         }
         for (int mode : {0, 1, 2, 3}) {
            Sample weights{};
            const bool integral = trial % 2 == 0;
            for (unsigned int i = 0; i < observations; ++i) {
               weights[i] = 1. + static_cast<int>(5. * draw());
               if (!integral)
                  weights[i] *= 0.25;
               if (trial % 8 == 3 && i % 2 == 0)
                  weights[i] = 0.;
               if (mode == 2 && i % 2 == 0)
                  weights[i] = -weights[i];
            }
            double sumWeight = 0.;
            Parameters exact{};
            std::vector<double> replicatedX, replicatedY;
            for (unsigned int i = 0; i < observations; ++i) {
               const double w = mode == 0 ? 1. : mode == 2 ? weights[i] * weights[i] : weights[i];
               sumWeight += w;
               exact[0] += w * x[i];
               exact[1] += w * y[i];
               if (integral || mode == 0) {
                  replicatedX.insert(replicatedX.end(), static_cast<unsigned int>(w), x[i]);
                  replicatedY.insert(replicatedY.end(), static_cast<unsigned int>(w), y[i]);
               }
            }
            exact[0] = model == 1 ? sumWeight / exact[0] : exact[0] / sumWeight;
            exact[1] /= sumWeight;
            const double perturbation = 0.8 * (2. * draw() - 1.);
            const Parameters start{model == 1 ? exact[0] * std::exp(perturbation) : exact[0] + perturbation,
                                   exact[1] + 0.8 * (2. * draw() - 1.)};
            const ROOT::Fit::UnBinData weighted =
               model == 2 ? ROOT::Fit::UnBinData(observations, x.data(), y.data(), weights.data(), true)
                          : ROOT::Fit::UnBinData(observations, x.data(), weights.data(), true);
            const ROOT::Fit::UnBinData replicated =
               model == 2 ? ROOT::Fit::UnBinData(replicatedX.size(), replicatedX.data(), replicatedY.data())
                          : ROOT::Fit::UnBinData(replicatedX.size(), replicatedX.data());
            for (int strategy : {0, 1, 2}) {
               Inspect(model, trial, mode, strategy, false, x, y, weights, weighted, start, exact, sumWeight);
               if (integral || mode == 0)
                  Inspect(model, trial, mode, strategy, true, x, y, weights, replicated, start, exact, sumWeight);
            }
         }
      }
   }
}
