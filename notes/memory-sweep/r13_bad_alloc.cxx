// Copy assignment frees the old storage before it allocates. If that throws, the destructor frees it again.
#include <cstdlib>
static bool gFail = false;
static void *testMalloc(std::size_t n) { return gFail ? nullptr : std::malloc(n); }
#define malloc testMalloc
#include <Minuit2/MnMatrix.h>
#undef malloc
#include <iostream>
#include <string>
using namespace ROOT::Minuit2;
int main(int argc, char **)
{
   try {
      if (argc > 1) { LAVector a(1), b(10); gFail = true; a = b; }
      else { LASymMatrix a(1), b(10); gFail = true; a = b; }
   } catch (std::bad_alloc &) { std::cout << "RESULT bad_alloc caught\n"; }
}
