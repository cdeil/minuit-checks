// n * (n + 1) / 2 in unsigned int wraps at 65,536 parameters. The matrix says it has 32,768 elements, a copy has only these.
#include <Minuit2/MnMatrix.h>
#include <iostream>
using namespace ROOT::Minuit2;
int main()
{
   LASymMatrix a(65536);
   std::cout << "RESULT size " << a.size() << " expected " << 65536ull * 65537 / 2 << '\n';
   LASymMatrix b(a);
   b(300, 300) = 1;
}
