#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnMinos.h>
#include <Minuit2/MnUserParameterState.h>
#include <chrono>
#include <cstdio>
#include <cstdlib>
using namespace ROOT::Minuit2;
struct F : FCNBase { // cheap coupled, non-quadratic: the worst case for the overhead of the matrix classes
   double operator()(std::vector<double> const &v) const override {
      double s = 0; const std::size_t n = v.size();
      for (std::size_t i = 0; i < n; ++i) { double a = v[i] - 1., b = v[i] - v[(i + 1) % n]; s += a * a + 0.5 * b * b + 0.1 * a * a * a * a; }
      return s; }
   double Up() const override { return 1.; }
};
int main(int c, char **a) {
   int n = atoi(a[1]), rep = atoi(a[2]); bool minos = c > 3; double best = 1e9, sum = 0; long calls = 0; F f;
   for (int r = 0; r < rep; ++r) {
      MnUserParameterState s; for (int i = 0; i < n; ++i) s.Add("p" + std::to_string(i), 3. + 0.1 * i, 0.5);
      auto t = std::chrono::steady_clock::now();
      FunctionMinimum m = MnMigrad(f, s, MnStrategy(2))(); if (minos) for (int i = 0; i < n; ++i) sum += MnMinos(f, m).Upper(i);
      best = std::min(best, std::chrono::duration<double>(std::chrono::steady_clock::now() - t).count()); sum += m.Fval() + m.UserState().Error(0); calls = m.NFcn(); }
   printf("%3d %s us %9.2f calls %ld sum %.17g\n", n, minos ? "minos" : "migrad", best * 1e6, calls, sum); }
