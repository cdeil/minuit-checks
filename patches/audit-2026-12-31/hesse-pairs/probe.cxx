#include <Minuit2/FCNBase.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnPrint.h>
#include <Minuit2/MnUserParameterState.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <random>
#include <string>
#include <vector>

using namespace ROOT::Minuit2;

struct Model final : FCNBase {
   int kind;
   int noiseKind;
   double shape;
   double offset;
   double rho;
   double noise;
   std::vector<double> center;
   std::vector<double> scale;
   mutable unsigned int calls = 0;
   mutable std::uint64_t rng;
   bool printSamples;

   Model(int kind, int noiseKind, double shape, double offset, double rho, double noise,
         std::vector<double> center, std::vector<double> scale, unsigned long seed, bool printSamples)
      : kind(kind), noiseKind(noiseKind), shape(shape), offset(offset), rho(rho), noise(noise),
        center(std::move(center)), scale(std::move(scale)), rng(seed + 13), printSamples(printSamples) {}

   double Up() const override { return 1.; }

   double operator()(const std::vector<double> &x) const override {
      ++calls;
      std::vector<double> z(x.size());
      for (std::size_t i = 0; i < x.size(); ++i)
         z[i] = (x[i] - center[i]) / scale[i];
      if (printSamples) {
         std::cerr << calls;
         for (double v : z) std::cerr << ' ' << std::setprecision(17) << v;
      }
      if (kind == 3) z[0] *= 1. + shape * z[1];
      if (kind == 5) z[0] += shape * z[1] * z[1];
      if (kind == 6) z[0] = std::expm1(shape * z[0]) / shape;
      double sum = 0.;
      double squares = 0.;
      for (double v : z) {
         sum += v;
         squares += v * v;
      }
      double result = (1. - rho) * squares + rho * sum * sum;
      if (kind == 1) {
         for (double v : z) result += std::pow(v,4) / (shape * shape);
      }
      if (kind == 2) result += std::pow(sum,4) / (shape * shape);
      if (kind == 4) {
         const double soft = sum * sum * (2. / (1. + std::hypot(1.,sum / shape)));
         result = (1. - rho) * squares + rho * soft;
      }
      if (kind == 7) {
         // Three independent Poisson counts equal to one, with means exp(u),
         // exp(v), exp(u+v), expressed in z=sqrt(2)*(u,v) and in -2 log L.
         const auto poisson = [](double t) { return 2. * (std::expm1(t) - t); };
         const double u = z[0] / std::sqrt(2.);
         const double v = z[1] / std::sqrt(2.);
         result = poisson(u) + poisson(v) + poisson(u + v);
      }
      if (noiseKind == 1) result = noise * std::round(result / noise);
      if (noiseKind == 2) {
         rng ^= rng >> 12;
         rng ^= rng << 25;
         rng ^= rng >> 27;
         result += noise * (std::ldexp(double((rng * UINT64_C(2685821657736338717)) >> 11), -52) - 1.);
      }
      if (printSamples) std::cerr << ' ' << std::setprecision(17) << result + offset << '\n';
      return result + offset;
   }
};

void run(unsigned long id, int n, int model, double shape, double rho, double offset, int units,
         double shift, double step, int bound, unsigned int strategy, unsigned int budget,
         int noiseKind, double noise, bool approximatePrecision, bool trace = false) {
   if (model == 7 && (n != 2 || rho != 0.5))
      std::abort();
   std::vector<double> scales(n, 1.);
   std::vector<double> centers(n, 0.);
   if (units) for (int i = 0; i < n; ++i) scales[i] = i % 2 == 0 ? 1e-4 : 1e4;
   for (int i = 0; i < n; ++i) centers[i] = (i % 2 == 0 ? 1. : -1.) * shift * scales[i];
   Model f(model, noiseKind, shape, offset, rho, noise, centers, scales, id, trace);
   MnUserParameterState state;
   for (int i = 0; i < n; ++i) {
      state.Add(std::to_string(i), centers[i], step * scales[i]);
      if (bound == 1) state.SetLowerLimit(i, centers[i] - 5. * scales[i]);
      if (bound == 2) state.SetLimits(i, centers[i] - 5. * scales[i], centers[i] + 7. * scales[i]);
      if (bound == 3) state.SetLowerLimit(i, centers[i] - 1e-3 * scales[i]);
   }
   if (approximatePrecision) state.SetPrecision(noise / (1. + std::abs(offset)));
   auto out = MnHesse{MnStrategy{strategy}}(f, state, budget);
   // At z=0 the Hessian is twice the equicorrelation matrix S.
   // For Up=1, the external covariance after removing units is S^-1.
   const double offdiag = -rho / ((1. - rho) * (1. + (n - 1) * rho));
   const double diag = 1. / (1. - rho) + offdiag;
   double diagError = NAN;
   double offdiagError = NAN;
   double firstDiag = NAN;
   double firstOffdiag = NAN;
   if (out.HasCovariance()) {
      diagError = offdiagError = 0.;
      for (int i = 0; i < n; ++i) {
         for (int j = 0; j <= i; ++j) {
            double c = (out.Covariance()(i, j) / scales[i]) / scales[j];
            double e = std::abs(c - (i == j ? diag : offdiag)) / diag;
            if (!std::isfinite(e)) e = std::numeric_limits<double>::infinity();
            double &m = i == j ? diagError : offdiagError;
            m = std::max(m, e);
            if (i == 0 && j == 0) firstDiag = c;
            if (i == 1 && j == 0) firstOffdiag = c;
         }
      }
   }
   std::cout << id << ' ' << n << ' ' << model << ' ' << shape << ' ' << rho << ' ' << offset << ' '
             << units << ' ' << shift << ' ' << step << ' ' << bound << ' ' << strategy << ' ' << budget << ' '
             << noiseKind << ' ' << noise << ' ' << approximatePrecision << ' ' << out.CovarianceStatus() << ' '
             << out.IsValid() << ' ' << diagError << ' ' << offdiagError << ' ' << firstDiag << ' ' << firstOffdiag
             << ' ' << diag << ' ' << offdiag << ' ' << f.calls << ' ' << out.NFcn() << '\n';
}

int main(int argc, char **argv) {
   MnPrint::SetGlobalLevel(-1);
   std::cout << std::setprecision(16)
             << "id n model shape rho offset units shift step bound strategy budget noiseKind noise precise status valid diagError offError C00 C01 exactC00 exactC01 actualCalls nFcn\n";
   if (argc > 1 && std::string(argv[1]) == "one") {
      if (argc != 17 && argc != 18) return 2;
      if (std::atoi(argv[16]) > 1) MnPrint::SetGlobalLevel(3);
      run(argc == 18 ? std::strtoul(argv[17], nullptr, 10) : 0, std::atoi(argv[2]), std::atoi(argv[3]), std::atof(argv[4]), std::atof(argv[5]),
          std::atof(argv[6]), std::atoi(argv[7]), std::atof(argv[8]), std::atof(argv[9]),
          std::atoi(argv[10]), std::atoi(argv[11]), std::atoi(argv[12]), std::atoi(argv[13]),
          std::atof(argv[14]), std::atoi(argv[15]), std::atoi(argv[16]));
      return 0;
   }
   unsigned long id = 0;
   if (argc > 1 && std::string(argv[1]) == "held") {
      std::mt19937_64 rng(15272199);
      auto unit = [&] { return double(rng() >> 11) * 0x1p-53; };
      auto power = [&](double lo, double hi) { return std::pow(10., lo + (hi - lo) * unit()); };
      for (; id < 28000; ++id) {
         const int n = (rng() & 1) ? 2 : 4;
         const int kind = rng() % 7;
         const double shape = power(-2., 2.);
         const double rho = (rng() & 1) ? 0.99 * unit() : 1. - power(-7., -0.5);
         const double offset = id % 3 == 0 ? 0. : power(0., 12.);
         const int units = id % 7 == 0;
         const double shift = id % 5 == 0 ? power(0., 5.) : 0.;
         const double step = power(-1., 3.);
         const int bound = id % 7 < 4 ? 0 : (id % 7) - 3;
         const unsigned int strategy = id % 4;
         const unsigned int noiseSelector = rng() % 4;
         const int noiseKind = noiseSelector < 2 ? 0 : noiseSelector - 1;
         const double noise = noiseKind ? power(-9., -2.) : 0.;
         run(id, n, kind, shape, rho, offset, units, shift, step, bound, strategy, 0, noiseKind, noise,
             noiseKind && id % 3 == 0);
      }
      return 0;
   }
   for (int n : {2, 4})
   for (int model = 0; model < 7; ++model)
   for (double shape : {0.003, 0.1, 1., 10.})
   for (double rho : {0.02, 0.3, 0.95})
   for (double offset : {0., 1e3, 1e5, 1e7, 1e11})
   for (int units : {0, 1})
   for (double shift : {0., 1e5})
   for (double step : {0.03, 1., 10., 1000.})
   for (int bound : {0, 1, 2, 3})
   for (unsigned int strategy : {0, 1, 2, 3}) {
      if (model == 0 && shape != 1.) continue;
      if ((model == 3 || model == 5 || model == 6) && shape < 0.1) continue;
      run(id++, n, model, shape, rho, offset, units, shift, step, bound, strategy, 0, 0, 0., false);
   }
   for (int n : {2, 4})
   for (int model : {0, 2, 3})
   for (double shape : {0.1, 1.})
   for (double rho : {0.3, 0.95})
   for (double offset : {0., 1e7})
   for (double step : {1., 1000.})
   for (int bound : {0, 2})
   for (unsigned int strategy : {0, 1, 3})
   for (int noiseKind : {1, 2})
   for (double noise : {1e-8, 1e-5, 1e-3})
   for (bool approximatePrecision : {false,true}) {
      if (model == 0 && shape != 1.) continue;
      run(id++, n, model, shape, rho, offset, 0, 0., step, bound, strategy, 0, noiseKind, noise, approximatePrecision);
   }
}
