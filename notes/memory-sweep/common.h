#pragma once
#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnContours.h>
#include <Minuit2/MnEigen.h>
#include <Minuit2/MnHesse.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnMinos.h>
#include <Minuit2/MnPlot.h>
#include <Minuit2/MnPrint.h>
#include <Minuit2/MnScan.h>
#include <Minuit2/MnUserParameterState.h>
#include <Minuit2/ContoursError.h>
#include <Minuit2/MinosError.h>
#include <Minuit2/Minuit2Minimizer.h>
#include <Math/Functor.h>
#include <cmath>
#include <iostream>
#include <limits>
#include <vector>
using namespace ROOT::Minuit2;
// sum of (x_i - i)^2
struct Quad : FCNBase {
   double operator()(std::vector<double> const &v) const override
   {
      double s = 0;
      for (std::size_t i = 0; i < v.size(); ++i) s += (v[i] - i) * (v[i] - i);
      return s;
   }
   double Up() const override { return 1.; }
};
inline MnUserParameterState two() { MnUserParameterState s; s.Add("a", 3., 1.); s.Add("b", 3., 1.); return s; }
