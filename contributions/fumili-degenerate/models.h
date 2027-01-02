// Least squares with analytic model derivatives, for FUMILI and MIGRAD. Counts calls.
#pragma once
#include "Minuit2/FumiliFCNBase.h"
#include "Minuit2/FumiliMinimizer.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnStrategy.h"
#include "Minuit2/MnUserParameterState.h"
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <random>
#include <string>
#include <vector>
using namespace ROOT::Minuit2;
using V = std::vector<double>;
// f(x, p, d): value, and derivatives in d
using Model = std::function<double(double, const V &, V &)>;
struct Chi2 final : FumiliFCNBase {
   Chi2(Model m, unsigned n, V x, V y, double s) : FumiliFCNBase(n), f(m), n(n), x(x), y(y), s(s), d(n) {}
   double operator()(const V &p) const override
   {
      ++calls;
      double c = 0;
      for (size_t i = 0; i < x.size(); i++) {
         double r = (f(x[i], p, d) - y[i]) / s;
         c += r * r;
      }
      return c;
   }
   double Up() const override { return 1; }
   bool HasGradient() const override { return false; }
   void EvaluateAll(const V &p) override
   {
      ++evals;
      double c = 0;
      V g(n), h(n * (n + 1) / 2);
      for (size_t i = 0; i < x.size(); i++) {
         double r = (f(x[i], p, d) - y[i]) / s;
         c += r * r;
         for (unsigned j = 0; j < n; j++) {
            g[j] += 2 * r * d[j] / s;
            for (unsigned k = 0; k <= j; k++)
               h[k + j * (j + 1) / 2] += 2 * d[j] * d[k] / (s * s);
         }
      }
      SetFCNValue(c);
      Gradient() = g;
      Hessian() = h;
   }
   Model f;
   unsigned n;
   V x, y;
   double s;
   mutable V d;
   mutable int calls = 0;
   int evals = 0;
};
