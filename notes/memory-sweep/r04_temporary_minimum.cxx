// MnMinos keeps a reference to the FunctionMinimum. A temporary is accepted and dies at the end of the line.
#include "common.h"
int main()
{
   Quad fcn;
   MnMigrad migrad(fcn, two());
   MnMinos minos(fcn, migrad());
   std::cout << "RESULT " << minos(0).first << '\n';
}
