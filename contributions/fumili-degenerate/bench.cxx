// bench SET [RELATIVE ERROR OF THE DERIVATIVES]: one line per fit. SET is degenerate, control, near or time.
#include "models.h"
#include <memory>
struct Case {
   std::string name;
   Model f;
   V truth, start;
   double x0, x1, noise;
   int n = 50;
   double eps = 0;
};
static double Exp(double x, double t) { return std::exp(-x / t); }
std::vector<Case> Degenerate()
{
   return {
      {"a*b*exp(-x/t)+c", [](double x, const V &p, V &d) { double e = Exp(x, p[2]), ab = p[0] * p[1];
          d = {p[1] * e, p[0] * e, ab * e * x / (p[2] * p[2]), 1}; return ab * e + p[3]; }, {2, 3, 1.5, .5}, {1, 1, 1, 0}, 0, 5, .1},
      {"peak+b1+b2", [](double x, const V &p, V &d) { double u = (x - p[1]) / p[2], e = std::exp(-u * u / 2);
          d = {e, p[0] * e * u / p[2], p[0] * e * u * u / p[2], 1, 1}; return p[0] * e + p[3] + p[4]; }, {5, 5, .8, 1, 1}, {3, 4.5, 1, .5, 0}, 0, 10, .2},
      {"guinier s*c^2*exp(-q2r2/3)+b", [](double q, const V &p, V &d) { double e = std::exp(-q * q * p[2] * p[2] / 3), s = p[0] * p[1] * p[1];
          d = {p[1] * p[1] * e, 2 * p[0] * p[1] * e, -s * e * 2 * q * q * p[2] / 3, 1}; return s * e + p[3]; }, {.5, 4, 20, .1}, {1, 2, 15, 0}, .005, .25, .05},
      {"a*(x/b)^-n", [](double x, const V &p, V &d) { double e = std::pow(x / p[1], -p[2]);
          d = {e, p[0] * p[2] * e / p[1], -p[0] * e * std::log(x / p[1])}; return p[0] * e; }, {3, 1.5, 1.8}, {1, 1, 1}, 1, 10, .05},
      // the other parameters are strongly correlated as well
      {"a*b*exp(-x/t)+c*exp(-x/u)", [](double x, const V &p, V &d) { double e = Exp(x, p[2]), g = Exp(x, p[4]), ab = p[0] * p[1];
          d = {p[1] * e, p[0] * e, ab * e * x / (p[2] * p[2]), g, p[3] * g * x / (p[4] * p[4])}; return ab * e + p[3] * g; }, {2, 2.5, .5, 3, 4}, {1.5, 2, .3, 1, 3}, 0, 10, .02},
      {"polynomial 6 + constant", [](double x, const V &p, V &d) { double s = p[6], t = 1; d.resize(7); d[6] = 1;
          for (int i = 0; i < 6; i++) { d[i] = t; s += p[i] * t; t *= x; } return s; }, {1, -1, .5, .2, -.1, .01, 1}, {0, 0, 0, 0, 0, 0, 0}, 0, 5, .1},
   };
}
std::vector<Case> Control()
{
   return {
      {"a*exp(-x/t)+c", [](double x, const V &p, V &d) { double e = Exp(x, p[1]);
          d = {e, p[0] * e * x / (p[1] * p[1]), 1}; return p[0] * e + p[2]; }, {6, 1.5, .5}, {1, 1, 0}, 0, 5, .1},
      {"peak+line", [](double x, const V &p, V &d) { double u = (x - p[1]) / p[2], e = std::exp(-u * u / 2);
          d = {e, p[0] * e * u / p[2], p[0] * e * u * u / p[2], 1, x}; return p[0] * e + p[3] + p[4] * x; }, {5, 5, .8, 1, .2}, {3, 4.5, 1, .5, 0}, 0, 10, .2},
      {"guinier", [](double q, const V &p, V &d) { double e = std::exp(-q * q * p[1] * p[1] / 3);
          d = {e, -p[0] * e * 2 * q * q * p[1] / 3, 1}; return p[0] * e + p[2]; }, {8, 20, .1}, {4, 15, 0}, .005, .25, .05},
      {"a*x^-n", [](double x, const V &p, V &d) { double e = std::pow(x, -p[1]);
          d = {e, -p[0] * e * std::log(x)}; return p[0] * e; }, {3, 1.8}, {1, 1}, 1, 10, .05},
      {"two exp", [](double x, const V &p, V &d) { double e = Exp(x, p[1]), g = Exp(x, p[3]);
          d = {e, p[0] * e * x / (p[1] * p[1]), g, p[2] * g * x / (p[3] * p[3])}; return p[0] * e + p[2] * g; }, {5, .5, 3, 4}, {3, .3, 1, 3}, 0, 10, .02},
      {"polynomial 6", [](double x, const V &p, V &d) { double s = 0, t = 1; d.resize(6);
          for (int i = 0; i < 6; i++) { d[i] = t; s += p[i] * t; t *= x; } return s; }, {1, -1, .5, .2, -.1, .01}, {0, 0, 0, 0, 0, 0}, 0, 5, .1},
   };
}
std::vector<Case> Near()
{
   std::vector<Case> r;
   for (double eps : {1e-1, 3e-2, 1e-2, 1e-3, 1e-4, 1e-5, 1e-6, 1e-7, 3e-8, 1e-8, 1e-9}) {
      char s[40];
      std::snprintf(s, 40, "near %.0e", eps);
      r.push_back({s, [eps](double x, const V &p, V &d) { double e = Exp(x, p[2]), w = 1 + eps * std::sin(3 * x);
          d = {e, w * e, (p[0] + p[1] * w) * e * x / (p[2] * p[2]), 1}; return (p[0] + p[1] * w) * e + p[3]; }, {3, 3, 1.5, .5}, {1, 1, 1, 0}, 0, 5, .1, 50, eps});
   }
   return r;
}
Chi2 Data(const Case &c, int seed)
{
   std::mt19937 rng(1000 + seed);
   std::normal_distribution<> g(0, 1);
   V x, y, d;
   for (int i = 0; i < c.n; i++) {
      x.push_back(c.x0 + (c.x1 - c.x0) * i / (c.n - 1));
      y.push_back(c.f(x[i], c.truth, d) + c.noise * g(rng));
   }
   return Chi2(c.f, c.truth.size(), x, y, c.noise);
}
V Start(const Case &c, int seed)
{
   std::mt19937 rng(5000 + seed);
   std::uniform_real_distribution<> u(.8, 1.25);
   V s = c.start;
   for (auto &v : s) v *= u(rng);
   return s;
}
int main(int argc, char **argv)
{
   MnPrint::SetGlobalLevel(-1);
   std::string set = argc > 1 ? argv[1] : "degenerate";
   auto cases = set == "degenerate" ? Degenerate() : set == "near" ? Near() : Control();
   if (set == "time") { auto d = Degenerate(); cases.insert(cases.end(), d.begin(), d.end()); }
   const double noise = argc > 2 ? std::atof(argv[2]) : 0;
   const int nseed = set == "near" ? 20 : set == "time" ? 10 : 50;
   for (auto &c : cases)
      for (const char *method : set == "time" ? std::vector<const char *>{"migrad", "tr", "ls"} : std::vector<const char *>{"migrad", "tr", "ls", "trs"})
         for (int strategy : {0, 1}) {
            double best = 1e99;
            int reps = set == "time" ? 7 : 1;
            for (int rep = 0; rep < reps; rep++) {
               double sum = 0; // time of the fits only, without making the data
               for (int inner = 0; inner < (set == "time" ? 30 : 1); inner++)
               for (int seed = 0; seed < nseed; seed++) {
                  Chi2 fcn = Data(c, seed);
                  if (noise > 0) { // derivatives with a relative error, as from finite differences
                     auto rng = std::make_shared<std::mt19937>(seed);
                     fcn.f = [f = c.f, rng, noise](double x, const V &p, V &d) { double v = f(x, p, d); std::normal_distribution<> g(0, noise);
                        for (auto &e : d) e *= 1 + g(*rng); return v; };
                  }
                  MnUserParameterState st;
                  V s = Start(c, seed);
                  for (size_t i = 0; i < s.size(); i++) st.Add("p" + std::to_string(i), s[i], .1);
                  auto run = [&] {
                     if (!std::strcmp(method, "migrad")) return MnMigrad(fcn, st, MnStrategy(strategy))(0, .1);
                     FumiliMinimizer fm; fm.SetMethod(method);
                     return fm.Minimize(fcn, st, MnStrategy(strategy), 0, .1);
                  };
                  auto t0 = std::chrono::steady_clock::now();
                  FunctionMinimum r = run();
                  sum += std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
                  if (set == "time") continue;
                  std::printf("%s|%s|%d|%d|%d|%a|%.3g|%d|%d|%d|%d|%d", c.name.c_str(), method, strategy, seed, r.IsValid(), r.Fval(), r.Edm(),
                              fcn.calls, fcn.evals, (int)r.Error().GetStatus(), r.UserState().CovarianceStatus(), r.HasReachedCallLimit());
                  for (auto v : r.UserState().Params()) std::printf("|%a", v);
                  for (auto v : r.UserState().Errors()) std::printf("|%a", v);
                  std::printf("\n");
               }
               best = std::min(best, sum);
            }
            if (set == "time") std::printf("%s|%s|%d|%.3f us per fit\n", c.name.c_str(), method, strategy, best / (30 * nseed) * 1e6);
         }
}
