#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>

namespace ROOT::Minuit2 {
void mnbins(double, double, int, double &, double &, int &, double &);
}

int main()
{
   std::cout << std::setprecision(17);
   for (double origin : {0., 1., -1., 125., -125., 1.e-30, -1.e-30, 1.e30, -1.e30}) {
      for (int power = -44; power <= 16; ++power) {
         const double span = std::ldexp(origin ? std::abs(origin) : 1., power);
         for (int bins : {6, 8, 11, 20, 33, 60, 110}) {
            for (double factor : {0.5, 0.9, 1., 1.125, 1.25, 1.75}) {
               const double low = origin - span * factor, high = origin + span;
               for (bool reverse : {false, true}) {
                  double begin, end, width;
                  int count;
                  ROOT::Minuit2::mnbins(reverse ? high : low, reverse ? low : high, bins, begin, end, count, width);
                  const double allowance = 2. * std::numeric_limits<double>::epsilon() *
                                           std::max(std::abs(low), std::abs(high));
                  const bool ok = count > 0 && count <= 2 * bins && width > 0. && begin <= low + allowance &&
                                  end >= high - allowance && std::abs(end - begin - count * width) <= 2 * allowance;
                  std::cout << origin << ' ' << power << ' ' << bins << ' ' << factor << ' ' << reverse << ' ' << ok
                            << ' ' << begin << ' ' << end << ' ' << count << ' ' << width << '\n';
               }
            }
         }
      }
   }
}
