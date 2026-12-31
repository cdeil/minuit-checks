#include <Fit/BinData.h>
#include <Fit/Chi2FCN.h>
#include <Fit/Fitter.h>
#include <Fit/PoissonLikelihoodFCN.h>
#include <Math/IParamFunction.h>

#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <memory>
#include <string>

namespace {
struct Calls {
   unsigned model = 0, grad = 0;
};

// One unknown coefficient. Record model calls across ROOT's clones.
class Rate final : public ROOT::Math::IParamMultiGradFunction {
public:
   Rate(double p, double bend, Calls &calls) : fP(p), fBend(bend), fCalls(&calls) {}
   Rate *Clone() const override { return new Rate(*this); }
   unsigned int NDim() const override { return 1; }
   unsigned int NPar() const override { return 1; }
   const double *Parameters() const override { return &fP; }
   void SetParameters(const double *p) override { fP = *p; }
   bool HasParameterHessian() const override { return true; }
   bool ParameterHessian(const double *, const double *, double *h) const override
   {
      *h = 0.;
      return true;
   }

private:
   double shape(double x) const { return 1. + fBend * (x - 1.) * (x - 1.); }
   double DoEvalPar(const double *x, const double *p) const override
   {
      ++fCalls->model;
      return (p ? *p : fP) * shape(*x);
   }
   double DoParameterDerivative(const double *x, const double *, unsigned) const override
   {
      ++fCalls->grad;
      return shape(*x);
   }
   double fP, fBend;
   Calls *fCalls;
};

using Pair = std::array<double, 2>;
enum Kind { Observed, Pearson, WeightedPearson, Poisson };
enum Volume { None, Absolute, Relative };

struct Case {
   Kind kind;
   Volume volume;
   bool integral;
   double bend;
   Pair y, widths;

   double prediction(unsigned i, double p) const
   {
      const double left = (i == 0 ? 0. : widths[0]) - 1.;
      const double w = widths[i];
      const double centre = left + 0.5 * w;
      const double square = integral ? centre * centre + w * w / 12.
                                    : (volume == None ? left * left : centre * centre);
      const double exposure = volume == None ? 1. : volume == Absolute ? w : w / std::min(widths[0], widths[1]);
      return p * exposure * (1. + bend * square);
   }

   double weight(unsigned i) const
   {
      if (kind != WeightedPearson)
         return 1.;
      if (y[i] == 0.)
         return (y[0] + y[1]) / (0.25 * y[0] + 2. * y[1]);
      return i == 0 ? 4. : 0.5;
   }

   double minimum() const
   {
      const double a = prediction(0, 1.), b = prediction(1, 1.);
      if (kind == Poisson)
         return (y[0] + y[1]) / (a + b);
      if (kind == Observed)
         return (a * y[0] + b * y[1]) / (a * a + b * b);
      return std::sqrt((weight(0) * y[0] * y[0] / a + weight(1) * y[1] * y[1] / b) /
                       (weight(0) * a + weight(1) * b));
   }

   double slope(double p) const
   {
      double score = 0.;
      for (unsigned i = 0; i < 2; ++i) {
         const double a = prediction(i, 1.), ratio = y[i] / (a * p);
         if (kind == Poisson)
            score += a * (1. - ratio);
         else if (kind == Observed)
            score += 2. * a * (a * p - y[i]);
         else
            score += weight(i) * a * (1. - ratio * ratio);
      }
      return score;
   }

   // Algebraic differences from the true minimum. No subtraction of large constants.
   double gap(double p) const
   {
      const double best = minimum(), d = p - best;
      const double a = prediction(0, 1.), b = prediction(1, 1.);
      if (kind == Poisson)
         return 2. * (y[0] + y[1]) * (d / best - std::log1p(d / best));
      if (kind == Observed)
         return (a * a + b * b) * d * d;
      return (weight(0) * a + weight(1) * b) * d * d / p;
   }

   void fill(ROOT::Fit::BinData &data) const
   {
      double left = 0.;
      for (unsigned i = 0; i < 2; ++i) {
         const double err = kind == Observed || y[i] == 0. ? 1. : std::sqrt(y[i] / weight(i));
         data.Add(left, y[i], err);
         left += widths[i];
         data.AddBinUpEdge(&left);
      }
      data.Opt().fBinVolume = volume != None;
      data.Opt().fNormBinVolume = volume == Relative;
      data.Opt().fIntegral = integral;
      data.Opt().fExpErrors = kind == Pearson || kind == WeightedPearson;
   }

   template <class Objective>
   void gradients(const Objective &obj, double start) const
   {
      const double delta = start * 1.e-5, lo = start - delta, hi = start + delta;
      const double numeric = (obj(&hi) - obj(&lo)) / (hi - lo);
      double supplied, sum = 0.;
      obj.Gradient(&start, &supplied);
      for (int i = 0; i < 2; ++i) {
         double g, h;
         const double value = obj.DataElement(&start, i, &g, &h, false);
         sum += kind == Poisson ? g : 2. * value * g;
      }
      std::cout << ',' << slope(start) << ',' << numeric << ',' << supplied << ',' << sum;
   }

   void run(unsigned id, double start, bool shared) const
   {
      auto ptr = std::make_shared<ROOT::Fit::BinData>(2, 1, ROOT::Fit::BinData::kValueError);
      auto &data = *ptr;
      fill(data);
      Calls calls;
      auto rate = std::make_shared<Rate>(start, bend, calls);
      auto &model = *rate;
      std::cout << "D," << id << ',' << kind << ',' << volume << ',' << integral << ',' << bend << ','
                << y[0] << ',' << y[1] << ',' << widths[0] << ',' << widths[1] << ',' << start << ',' << minimum();
      if (shared && kind == Poisson)
         gradients(ROOT::Fit::PoissonLLGradFunction(ptr, rate), start);
      else if (shared)
         gradients(ROOT::Fit::Chi2GradFunction(ptr, rate), start);
      else if (kind == Poisson)
         gradients(ROOT::Fit::PoissonLLGradFunction(data, model), start);
      else
         gradients(ROOT::Fit::Chi2GradFunction(data, model), start);
      std::cout << '\n';
      for (const char *method : {"Migrad", "Fumili"}) {
         for (int strategy : {0, 1, 2}) {
            for (bool analytical : {false, true}) {
               ROOT::Fit::Fitter fitter;
               model.SetParameters(&start);
               calls = {};
               fitter.SetFunction(model, analytical);
               fitter.Config().SetMinimizer("Minuit2", method);
               fitter.Config().MinimizerOptions().SetStrategy(strategy);
               fitter.Config().MinimizerOptions().SetTolerance(0.1);
               auto &setting = fitter.Config().ParSettings(0);
               setting.SetLowerLimit(1.e-7);
               setting.SetStepSize(0.1 * start);
               const bool ok = shared ? (kind == Poisson ? fitter.LikelihoodFit(ptr) : fitter.Fit(ptr))
                                      : (kind == Poisson ? fitter.LikelihoodFit(data) : fitter.Fit(data));
               const auto &r = fitter.Result();
               const double point = r.Parameter(0);
               std::cout << "F," << id << ',' << method << ',' << strategy << ',' << analytical << ',' << ok << ','
                         << r.IsValid() << ',' << point << ',' << gap(point) << ',' << r.NCalls() << ',' << calls.model
                         << ',' << calls.grad << ',' << r.CovMatrixStatus() << ',' << r.Error(0) << '\n';
            }
         }
      }
   }
};
} // namespace

int main(int argc, char **argv)
{
   const bool poissonIntegral = argc > 1 && std::string(argv[1]) == "poisson-integral";
   std::cout << std::setprecision(17);
   unsigned id = 0;
   for (Kind kind : {Observed, Pearson, WeightedPearson, Poisson}) {
      for (bool integral : {false, true}) {
         if ((kind == Poisson && integral) != poissonIntegral)
            continue;
         for (Volume volume : {None, Absolute, Relative}) {
            for (double bend : {0., 0.03125}) {
               for (Pair width : {Pair{1., 1.}, Pair{2., 8.}, Pair{4., 1.}, Pair{0.25, 1.5}}) {
                  for (Pair y : {Pair{1., 9.}, Pair{20., 1.}, Pair{0., 6.}, Pair{3., 3.}, Pair{1., 0.}}) {
                     const Case problem{kind, volume, integral, bend, y, width};
                     for (double p : {(y[0] + y[1]) / 2., 0.45 * problem.minimum(), 1.8 * problem.minimum()})
                        problem.run(id++, p, argc > 1 && std::string(argv[1]) == "shared");
                  }
               }
            }
         }
      }
   }
}
