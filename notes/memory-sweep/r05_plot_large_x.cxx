// Text plot of a scan: x values that are large compared with their range overflow int and index the line buffer.
#include "common.h"
int main(int argc, char **argv)
{
   const double x0 = argc > 1 ? std::atof(argv[1]) : 1.7e9; // for example a time stamp in s, scanned over 4 s
   std::vector<std::pair<double, double>> p;
   for (int i = 0; i <= 40; ++i) p.emplace_back(x0 + 0.1 * (i - 20), (i - 20) * (i - 20));
   MnPlot()(p);
   std::cout << "RESULT ok\n";
}
