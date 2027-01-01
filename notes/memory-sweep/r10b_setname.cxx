// The same in the Minuit2 interface: SetName allows a name twice, the result has one parameter less.
#include "common.h"
int main()
{
   Quad fcn;
   MnUserParameters p;
   p.Add("a", 3., 1.);
   p.Add("b", 3., 1.);
   p.SetName(1, "a");
   FunctionMinimum min = MnMigrad(fcn, p)();
   std::cout << "parameters " << min.UserState().MinuitParameters().size() << '\n';
   std::cout << "RESULT " << min.UserState().Value(1) << '\n';
}
