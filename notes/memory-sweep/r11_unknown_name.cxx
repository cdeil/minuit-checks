// A misspelled parameter name.
#include "common.h"
int main()
{
   MnUserParameterState s = two();
   s.Fix("typo");
   std::cout << "RESULT " << s.VariableParameters() << '\n';
}
