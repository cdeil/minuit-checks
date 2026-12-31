#include "MnCallLimits.h"

#include <algorithm>
#include <cassert>
#include <cstdint>
#include <limits>
#include <random>

using ROOT::Minuit2::Detail::DefaultCallLimit;
using ROOT::Minuit2::Detail::DefaultMinosCallLimit;

int main()
{
   const auto check = [](unsigned int n) {
      using Wide = unsigned __int128;
      const Wide max = std::numeric_limits<int>::max();
      const Wide width = n;
      const Wide calls = 200 + 100 * width + 5 * width * width;
      assert(DefaultCallLimit(n) == std::min(max, calls));
      assert(DefaultMinosCallLimit(n) == std::min(max, 2 * (width + 1) * calls));
   };

   for (unsigned int n = 0; n < 100000; ++n)
      check(n);
   check(std::numeric_limits<unsigned int>::max());
   std::mt19937 uniform(0x5bddf0);
   for (unsigned int i = 0; i < 100000; ++i)
      check(uniform());
}
