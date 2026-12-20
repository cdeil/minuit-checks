// Stream the same result header used by goofit.js, without the call trace.
#include <iomanip>
#include <iostream>
#include <limits>

extern "C" const double *runFit(int method, double x, double y);
extern "C" double convert(double x, double lower, double upper);

int main() {
   double x, y, lower, upper;
   if (!(std::cin >> x >> y)) return 1;
   std::cout << std::setprecision(std::numeric_limits<double>::max_digits10);
   for (int method = 0; method < 4; ++method) {
      const auto *result = runFit(method, x, y);
      for (int i = 0; i < 14; ++i) std::cout << result[i] << (i == 13 ? '\n' : ' ');
   }
   while (std::cin >> x >> lower >> upper) std::cout << convert(x, lower, upper) << '\n';
}
