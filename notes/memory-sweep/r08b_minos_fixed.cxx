#include "common.h"
int main()
{
   Quad fcn;
   MnUserParameterState s = two();
   s.Add("c", 2., 1.);
   s.Fix("c");
   FunctionMinimum min = MnMigrad(fcn, s)();
   std::cout << "RESULT " << MnMinos(fcn, min)(2).first << '\n';
}
