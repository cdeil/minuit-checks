#ifdef NDEBUG
#error These tests require active assertions.
#endif

#include "Fit/UnBinData.h"
#include "Fit/Fitter.h"
#include "Math/WrappedParamFunction.h"

#include <array>
#include <cassert>
#include <cmath>
#include <iostream>
#include <string_view>

using ROOT::Fit::DataOptions;
using ROOT::Fit::DataRange;
using ROOT::Fit::UnBinData;

constexpr unsigned n = 5;
constexpr std::array<double, n> x{-2., -1., 0., 1., 2.};
constexpr std::array<double, n> y{0., 5., -2., 3., -1.};
constexpr std::array<double, n> w{1., 2., 1., 4., 8.};
constexpr std::array<const double *, 2> columns{x.data(), w.data()};
constexpr std::array<const double *, 3> columns2{x.data(), y.data(), w.data()};
const DataRange all(-2., 2.);
const DataRange middle(-1., 1.);

double Gaussian(const double *point, const double *mean)
{
   const double delta = point[0] - mean[0];
   return 0.3989422804014327 * std::exp(-0.5 * delta * delta);
}

void CheckFit(const UnBinData &data, unsigned first = 0, unsigned count = n, bool weighted = true)
{
   assert(data.NPoints() == count);
   assert(data.NDim() == 1);
   assert(data.IsWeighted() == weighted);
   double sum = 0.;
   double weightedSum = 0.;
   for (unsigned i = 0; i < count; ++i) {
      const double weight = weighted ? w.at(first + i) : 1.;
      assert(data.Coords(i)[0] == x.at(first + i));
      assert(data.Weight(i) == weight);
      if (weighted)
         assert(*data.WeightsPtr(i) == weight);
      sum += weight;
      weightedSum += weight * x.at(first + i);
   }

   double start = 0.5;
   ROOT::Math::WrappedParamFunction model(&Gaussian, 1, 1, &start);
   ROOT::Fit::Fitter fitter;
   fitter.SetFunction(model);
   fitter.Config().SetMinimizer("Minuit2", "Migrad");
   fitter.Config().SetWeightCorrection(weighted);
   const bool ok = fitter.Fit(data);
   assert(ok);
   assert(fitter.Result().IsValid());
   const double expected = weightedSum / sum;
   const double found = fitter.Result().Parameter(0);
   std::cout << "points=" << count << " dim=" << data.NDim()
             << " mean=" << found << " expected=" << expected << std::endl;
   assert(std::abs(found - expected) < 1e-5);
}

void AddAll(UnBinData &data)
{
   data.Add(x[0], w[0]);
   for (unsigned i = 1; i < n; ++i)
      data.Add(&x[i], w[i]);
}

int main(int argc, char **argv)
{
   assert(argc == 2);
   const std::string_view test(argv[1]);
   if (test == "owned") {
      UnBinData data(n, 1, true);
      AddAll(data);
      CheckFit(data);
   } else if (test == "owned_range") {
      UnBinData data(all, n, 1, true);
      assert(data.Range().Size(0) == 1);
      AddAll(data);
      CheckFit(data);
   } else if (test == "owned_options_range") {
      DataOptions options;
      options.fIntegral = true;
      UnBinData data(options, all, n, 1, true);
      assert(data.Opt().fIntegral);
      assert(data.Range().Size(0) == 1);
      AddAll(data);
      CheckFit(data);
   } else if (test == "external_iterator") {
      const UnBinData data(n, 1, columns.begin(), true);
      assert(data.WeightsPtr(0) == w.data());
      CheckFit(data);
   } else if (test == "external_arrays") {
      const UnBinData data(n, x.data(), w.data(), true);
      assert(data.WeightsPtr(0) == w.data());
      CheckFit(data);
   } else if (test == "range_arrays") {
      const UnBinData data(n, x.data(), w.data(), middle, true);
      assert(data.WeightsPtr(0) != &w[1]);
      CheckFit(data, 1, 3);
   } else if (test == "range_iterator_legacy") {
      const UnBinData data(n, 2, columns.begin(), middle, true);
      assert(data.WeightsPtr(0) != &w[1]);
      CheckFit(data, 1, 3);
   } else if (test == "append_legacy") {
      UnBinData data;
      data.Append(1, 2, true);
      data.Add(x[0], w[0]);
      data.Append(n - 1, 2, true);
      for (unsigned i = 1; i < n; ++i)
         data.Add(x[i], w[i]);
      CheckFit(data);
   } else if (test == "append_unweighted") {
      UnBinData data;
      data.Append(2, 1);
      data.Add(x[0]);
      data.Add(x[1]);
      data.Append(n - 2, 1);
      for (unsigned i = 2; i < n; ++i)
         data.Add(x[i]);
      CheckFit(data, 0, n, false);
   } else if (test == "external_iterator_2d") {
      const UnBinData data(n, 2, columns2.begin(), true);
      assert(data.NPoints() == n);
      assert(data.NDim() == 2);
      assert(data.IsWeighted());
      for (unsigned i = 0; i < n; ++i) {
         assert(data.Coords(i)[0] == x[i]);
         assert(data.Coords(i)[1] == y[i]);
         assert(data.Weight(i) == w[i]);
      }
   } else {
      return 2;
   }
}
