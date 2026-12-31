#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnPrint.h>
#include <Minuit2/NumericalDerivator.h>

#include <iomanip>
#include <iostream>

using namespace ROOT::Minuit2;

namespace {

// Mimic the multiprocess RooFit worker's full internal array and preseeded
// objective. Minuit's ordinary objective calls still use external coordinates.
class Profile final : public FCNBase {
public:
   Profile(double lower, double upper, double fixed, double start, bool preseed)
      : fPreseed(preseed), fParameters{{"fixed", fixed, 0.1, lower, upper}, {"x", start, 0.1}},
        fPrevious(fParameters.size())
   {
      fParameters[0].Fix();
      fDerivator.SetInitialGradient(fParameters, fPrevious);
   }
   double Up() const override { return 1.; }
   bool HasGradient() const override { return true; }
   GradientParameterSpace gradParameterSpace() const override { return GradientParameterSpace::Internal; }

   double operator()(const std::vector<double> &x) const override
   {
      ++fCalls;
      const double u = x[1] - x[0];
      return u * u * (1. + u * u);
   }

   std::vector<double> Gradient(const std::vector<double> &x) const override
   {
      ++fGradient;
      fWorkerFixed = fDerivator.Int2ext(fParameters[0], x[0]);
      const auto results = fDerivator.Differentiate(x.size(), this, x.data(), fParameters, fPrevious);
      return {results[0].derivative, results[1].derivative};
   }

   using FCNBase::GradientWithPrevResult;
   std::vector<double> GradientWithPrevResult(const std::vector<double> &x, double *g, double *g2, double *ds,
                                              double value) const override
   {
      ++fGradient;
      fWorkerFixed = fDerivator.Int2ext(fParameters[0], x[0]);
      if (fPreseed)
         fDerivator.PreseedFVal(value, x);

      std::vector<DerivatorElement> previous;
      for (unsigned i = 0; i < x.size(); ++i)
         previous.push_back({g[i], g2[i], ds[i]});

      const auto results = fDerivator.Differentiate(x.size(), this, x.data(), fParameters, previous);
      for (unsigned i = 0; i < x.size(); ++i) {
         g2[i] = results[i].second_derivative;
         ds[i] = results[i].step_size;
      }
      fWorkerGrad = results[1].derivative;
      fWorkerG2 = results[1].second_derivative;
      return {results[0].derivative, results[1].derivative};
   }

   mutable double fWorkerFixed = 0.;
   mutable double fWorkerGrad = 0.;
   mutable double fWorkerG2 = 0.;
   mutable unsigned fCalls = 0;
   mutable unsigned fGradient = 0;

private:
   const bool fPreseed;
   std::vector<ROOT::Fit::ParameterSettings> fParameters;
   std::vector<DerivatorElement> fPrevious;
   mutable NumericalDerivator fDerivator;
};

} // namespace

int main()
{
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(17);
   std::cout << "width,sign,distance,start,preseed,strategy,valid,x_error,value,edm,worker_fixed,worker_grad,"
                "worker_g2,actual_fcn,reported_fcn,grad\n";
   for (double width : {100., 1.e4, 1.e5, 1.e6})
      for (int sign : {1, -1})
         for (double distance : {0., 1.e-7, 0.5})
            for (double start : {0.1, 0.3, 0.6, 1., 2.})
               for (bool preseed : {false, true})
                  for (unsigned strategy : {0, 1, 2}) {
                     const double lower = sign == 1 ? 0. : -width;
                     const double upper = sign == 1 ? width : 0.;
                     const double fixed = sign * distance;
                     const double x = fixed + sign * start;
                     Profile profile(lower, upper, fixed, x, preseed);
                     MnUserParameterState state;
                     state.Add("fixed", fixed, 0.1, lower, upper);
                     state.Fix(0);
                     state.Add("x", x, 0.1);
                     const auto minimum = MnMigrad(profile, state, MnStrategy{strategy})(0, 1.e-4);
                     std::cout << width << ',' << sign << ',' << distance << ',' << start << ',' << preseed
                               << ',' << strategy << ',' << minimum.IsValid() << ','
                               << minimum.UserState().Value("x") - fixed << ',' << minimum.Fval() << ','
                               << minimum.Edm() << ',' << profile.fWorkerFixed << ',' << profile.fWorkerGrad << ','
                               << profile.fWorkerG2 << ',' << profile.fCalls << ',' << minimum.NFcn() << ','
                               << profile.fGradient << '\n';
                  }
}
