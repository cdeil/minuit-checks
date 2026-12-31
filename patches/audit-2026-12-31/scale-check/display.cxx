#include <cmath>
#include <iomanip>
#include <iostream>

namespace ROOT::Minuit2 {
void mnbins(double, double, int, double &, double &, int &, double &);
}

int main()
{
   std::cout << std::setprecision(17);
   for (double offset : {0., 1., 125., -125.}) {
      constexpr double halfwidth = 2.e-8;
      const double low = offset - halfwidth;
      const double high = offset + halfwidth;
      double displayLow, displayHigh, width;
      int count;
      ROOT::Minuit2::mnbins(low, high, 60, displayLow, displayHigh, count, width);
      const bool contains = displayLow <= low && high <= displayHigh;
      std::cout << offset << " " << displayLow << " " << displayHigh << " " << count << " " << width << " " << contains << '\n';
   }
}
