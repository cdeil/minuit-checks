// Random fits with a known minimum, each followed by HESSE on the FunctionMinimum.
// Prints one line per fit: what the minimum says after MIGRAD, after HESSE without and with the EDM goal,
// and after the step that iminuit uses instead (update_fmin), and how far the point is from the true minimum.
//
// Build against standalone Minuit2 (libMinuit2.a, libMinuit2Math.a). With -DNO_GOAL it builds against a
// Minuit2 that has no FunctionMinimum::EdmGoal() and prints only what that version does.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinimumState.h"
#include "Minuit2/MnFcn.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMachinePrecision.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnStrategy.h"
#include "Minuit2/MnUserParameters.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <random>
#include <vector>

using namespace ROOT::Minuit2;

enum Kind { kQuadratic, kQuartic, kRosenbrock, kNoise, kSingle, kKink, kGaussNLL, kNKinds };
const char *kindName[] = {"quadratic", "quartic", "rosenbrock", "noise", "single", "kink", "gauss_nll"};

struct Problem final : FCNBase {
   Kind kind = kQuadratic;
   unsigned int n = 1;
   double up = 1.;
   std::vector<double> x0; // the true minimum
   std::vector<double> l;  // n x n matrix of the quadratic form
   double amp = 0.;        // size of the noise or of the kink
   double nData = 0., mean = 0., sigma = 1.; // sufficient statistics of the Gaussian sample

   double Up() const override { return up; }

   // 0.5 * |L (x - x0)|^2
   double Quadratic(const std::vector<double> &p, int power) const
   {
      double sum = 0.;
      for (unsigned int i = 0; i < n; ++i) {
         double y = 0.;
         for (unsigned int j = 0; j < n; ++j)
            y += l[i * n + j] * (p[j] - x0[j]);
         sum += power == 2 ? 0.5 * y * y : y * y * y * y;
      }
      return sum;
   }

   // the function without noise and rounding, minus its value at the true minimum
   double Smooth(const std::vector<double> &p) const
   {
      switch (kind) {
      case kQuartic: return Quadratic(p, 4);
      case kRosenbrock: {
         double sum = 0.;
         for (unsigned int i = 0; i + 1 < n; ++i) {
            const double a = p[i] - x0[i] + 1., b = p[i + 1] - x0[i + 1] + 1.;
            sum += 100. * (b - a * a) * (b - a * a) + (1. - a) * (1. - a);
         }
         return sum;
      }
      case kKink: return Quadratic(p, 2) + amp * std::fabs(p[0] - x0[0]);
      case kGaussNLL: {
         const double d = mean - p[0];
         const double s = std::fabs(p[1]); // symmetric in the width, so that a fit without limits meets no NaN
         return nData * (std::log(s) + (sigma * sigma + d * d) / (2. * s * s)) - nData * (std::log(sigma) + 0.5);
      }
      default: return Quadratic(p, 2);
      }
   }

   double operator()(const std::vector<double> &p) const override
   {
      const double f = Smooth(p);
      if (kind == kNoise) {
         // the same pseudo-random number in [-1, 1] for the same point, uncorrelated between points
         std::uint64_t h = 1469598103934665603ULL;
         for (unsigned int i = 0; i < n; ++i) {
            std::uint64_t bits;
            std::memcpy(&bits, &p[i], sizeof(bits));
            h = (h ^ bits) * 1099511628211ULL;
            h ^= h >> 29;
         }
         h *= 0x9E3779B97F4A7C15ULL;
         return f + amp * (2. * static_cast<double>(h >> 11) / 9007199254740992. - 1.);
      }
      if (kind == kSingle)
         return static_cast<double>(static_cast<float>(f + amp));
      return f;
   }
};

struct Verdict {
   int valid, above, limit, errorValid, accurate;
   double edm;
   int nfcn;
   double dcovar;
};

Verdict verdict(const FunctionMinimum &min)
{
   return {min.IsValid(), min.IsAboveMaxEdm(), min.HasReachedCallLimit(), min.Error().IsValid(), min.HasAccurateCovar(),
           min.Edm(), min.NFcn(), min.Error().Dcovar()};
}

void print(const Verdict &v)
{
   std::printf(" %d %d %d %d %d %.6g %d %.3g", v.valid, v.above, v.limit, v.errorValid, v.accurate, v.edm, v.nfcn, v.dcovar);
}

FunctionMinimum::Status flag(const FunctionMinimum &min)
{
   if (min.HasReachedCallLimit())
      return FunctionMinimum::MnReachedCallLimit;
   if (min.IsAboveMaxEdm() && !std::isnan(min.Edm()))
      return FunctionMinimum::MnAboveMaxEdm;
   return FunctionMinimum::MnValid;
}

// the step that iminuit uses instead of the overload of MnHesse (update_fmin in its bindings)
void iminuitUpdate(const MnHesse &hesse, const FCNBase &fcn, FunctionMinimum &min, unsigned int maxcalls, double goal)
{
   MnFcn mfcn{fcn, min.UserState().Trafo(), 0};
   MinimumState st = hesse(mfcn, min.State(), min.UserState().Trafo(), maxcalls);
   const double edm = st.Edm();
   if (edm > 10 * goal)
      min.Add(st, FunctionMinimum::MnAboveMaxEdm);
   else if (st.Error().HasReachedCallLimit())
      min.Add(st, FunctionMinimum::MnReachedCallLimit);
   else if (st.Error().IsAvailable())
      min.Add(st);
}

int main(int argc, char **argv)
{
   const int nFits = argc > 1 ? std::atoi(argv[1]) : 1000;       // per kind and strategy
   const bool tightCalls = argc > 2 && std::atoi(argv[2]) != 0; // random small call limit for MIGRAD
   MnPrint::SetGlobalLevel(-1);
   std::printf("# id kind n strategy maxfcn goal dtrue | after MIGRAD | HESSE without goal | HESSE with goal | "
               "HESSE with goal, default call limit | iminuit\n");
   std::printf("# each block: valid above_max_edm call_limit error_valid accurate edm nfcn dcovar\n");

   for (int k = 0; k < kNKinds; ++k) {
      std::mt19937_64 rng(1000 + k);
      std::uniform_real_distribution<double> uni(0., 1.);
      std::normal_distribution<double> gauss(0., 1.);
      for (int iFit = 0; iFit < nFits; ++iFit) {
         Problem fcn;
         fcn.kind = static_cast<Kind>(k);
         fcn.n = 1 + static_cast<unsigned int>(5 * uni(rng));
         if (fcn.kind == kRosenbrock)
            fcn.n = std::max(fcn.n, 2u);
         if (fcn.kind == kGaussNLL)
            fcn.n = 2;
         const unsigned int n = fcn.n;
         fcn.x0.resize(n);
         fcn.l.resize(n * n);
         for (unsigned int i = 0; i < n; ++i) {
            fcn.x0[i] = 3. * gauss(rng);
            const double scale = std::pow(10., 2. * uni(rng));
            for (unsigned int j = 0; j < n; ++j)
               fcn.l[i * n + j] = scale * (gauss(rng) + (i == j ? 2. : 0.));
         }
         if (fcn.kind == kNoise)
            fcn.amp = std::pow(10., -9. + 4. * uni(rng));
         if (fcn.kind == kSingle)
            fcn.amp = std::pow(10., 3. * uni(rng)); // offset that sets the size of the rounding steps
         if (fcn.kind == kKink)
            fcn.amp = std::pow(10., -1. + 2. * uni(rng));
         if (fcn.kind == kGaussNLL) {
            fcn.up = 0.5;
            fcn.nData = std::floor(std::pow(10., 1.3 + 2. * uni(rng)));
            fcn.mean = fcn.x0[0];
            fcn.sigma = std::pow(10., -1. + 2. * uni(rng));
            fcn.x0[1] = fcn.sigma;
         }

         MnUserParameters upar;
         std::vector<double> start(n);
         for (unsigned int i = 0; i < n; ++i) {
            start[i] = fcn.x0[i] + 2. * gauss(rng);
            const double err = std::pow(10., -2. + 2. * uni(rng));
            upar.Add("p" + std::to_string(i), start[i], err);
         }
         if (fcn.kind == kGaussNLL) {
            // start within a few standard errors, with a lower limit on the width in half of the fits
            const double errMean = fcn.sigma / std::sqrt(fcn.nData);
            upar.SetValue(0u, fcn.mean + 5. * errMean * gauss(rng));
            upar.SetError(0u, errMean);
            upar.SetValue(1u, fcn.sigma * std::pow(10., -0.5 + uni(rng)));
            upar.SetError(1u, 0.1 * fcn.sigma);
            if (uni(rng) < 0.5)
               upar.SetLowerLimit(1u, 0.);
         }
         const unsigned int maxfcn = tightCalls ? 20 + static_cast<unsigned int>(180 * uni(rng)) : 0;
         const unsigned int hesseCalls = 200 + 100 * n + 5 * n * n;
         const double tolerance = 0.1;
         const double goal = 0.002 * std::max(tolerance * fcn.up, MnMachinePrecision().Eps2());

         for (int strategy = 0; strategy < 3; ++strategy) {
            const MnStrategy strat(strategy);
            FunctionMinimum min = MnMigrad(fcn, upar, strat)(maxfcn, tolerance);
            const Verdict afterMigrad = verdict(min);
            const double dtrue = fcn.Smooth(min.UserState().Params()) / fcn.up;
            const MnHesse hesse(strat);
            const auto copy = [&]() { return FunctionMinimum(min.Seed(), min.States(), min.Up(), flag(min)); };

            // HESSE with its own budget of calls: the limit of the overload counts the calls of MIGRAD too
            FunctionMinimum withoutGoal = copy();
            hesse(fcn, withoutGoal, min.NFcn() + hesseCalls);
            FunctionMinimum withGoal = copy();
            FunctionMinimum defaultLimit = copy();
#ifndef NO_GOAL
            // MIGRAD stores the goal, unless the seed has used up the calls already
            if (std::fabs(min.EdmGoal() - goal) > 1e-12 * goal && !(min.EdmGoal() == 0 && min.States().size() == 1 && min.HasReachedCallLimit()))
               std::printf("# unexpected goal %g instead of %g\n", min.EdmGoal(), goal);
            withGoal.SetEdmGoal(goal);
            defaultLimit.SetEdmGoal(goal);
#endif
            hesse(fcn, withGoal, min.NFcn() + hesseCalls);
            hesse(fcn, defaultLimit);
            FunctionMinimum iminuit = copy();
            iminuitUpdate(hesse, fcn, iminuit, 0, goal);

            std::printf("%d %s %u %d %u %.6g %.6g |", iFit, kindName[k], n, strategy, maxfcn, goal, dtrue);
            print(afterMigrad);
            std::printf(" |");
            print(verdict(withoutGoal));
            std::printf(" |");
            print(verdict(withGoal));
            std::printf(" |");
            print(verdict(defaultLimit));
            std::printf(" |");
            print(verdict(iminuit));
            std::printf("\n");
         }
      }
   }
}
