#include "common.h"
int main()
{
   Quad fcn;
   MnMigrad migrad(fcn, two());
   MnContours contours(fcn, migrad());
   std::cout << "RESULT " << contours(0, 1, 8).size() << '\n';
}
