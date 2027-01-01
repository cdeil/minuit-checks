// Text plot of a scan with infinite or NaN function values.
#include "common.h"
int main(int argc, char **)
{
   const double bad = argc > 1 ? std::nan("") : std::numeric_limits<double>::infinity();
   std::vector<std::pair<double, double>> p;
   for (int i = 0; i <= 40; ++i) p.emplace_back(i, i < 5 ? bad : (i - 20) * (i - 20));
   MnPlot()(p);
   std::cout << "RESULT ok\n";
}
