#include <Minuit2/MinimumError.h>
#include <Minuit2/MinimumState.h>
#include <Minuit2/MnUserParameterState.h>

#include <iostream>
#include <limits>

using namespace ROOT::Minuit2;

int main()
{
   std::cout << std::boolalpha;
#ifndef CHECK_EQUALITY_STATE
   MnAlgebraicSymMatrix inverse(1);
   inverse(0, 0) = 0.5;
   MnAlgebraicSymMatrix firstHessian(1);
   firstHessian(0, 0) = 2.;
   MnAlgebraicSymMatrix secondHessian(1);
   secondHessian(0, 0) = 3.;
   const MinimumError first(inverse, firstHessian, 0.);
   const MinimumError second(inverse, secondHessian, 0.);
   std::cout << "supplied hessians=" << first.Hessian()(0, 0) << ',' << second.Hessian()(0, 0)
             << " equal=" << (first == second) << '\n';

   const MinimumError lazyFirst(inverse, 0.);
   const MinimumError lazySecond(inverse, 0.);
   const bool equalBefore = lazyFirst == lazySecond;
   const auto lazyHessian = lazyFirst.Hessian()(0, 0);
   std::cout << "lazy hessian=" << lazyHessian << " equal_before=" << equalBefore
             << " equal_after=" << (lazyFirst == lazySecond) << '\n';

   const MinimumParameters parameters(3., MinimumParameters::MnValid);
   const MinimumState failed(parameters, std::numeric_limits<double>::quiet_NaN(), 1);
   const MinimumState copied = failed;
   std::cout << "nan state equal_to_copy=" << (failed == copied) << '\n';
#endif

   MnUserParameterState narrow;
   narrow.Add("p", 0., 1., -1., 1.);
   narrow.Fix(0);
   narrow.SetValue(0, 2.);
   auto wide = narrow;
   wide.SetValue(0, 3.);
   std::cout << "clamped fixed values=" << narrow.Value(0) << ',' << wide.Value(0)
             << " callback_cache=" << narrow.Trafo().InitialParValues()[0] << ','
             << wide.Trafo().InitialParValues()[0] << " states_equal=" << (narrow == wide) << '\n';
   wide = narrow;
   wide.SetPrecision(1.e-10);
   std::cout << "precision comparison equal_with_different_eps=" << (narrow == wide) << '\n';
}
