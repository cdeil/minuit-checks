# ROOT Minuit2 in C++

Use the package and conventions of the project. This direct example uses public Minuit2 headers and an ordinary scalar objective. Keep the FCN and the minimum alive while running MINOS.

```cpp
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"
#include "Minuit2/MnHesse.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnMinos.h"
#include "Minuit2/MnUserParameterState.h"
#include <cmath>
#include <iostream>
#include <vector>

struct Fit : ROOT::Minuit2::FCNBase {
   mutable unsigned calls = 0;
   double operator()(const std::vector<double> &p) const override {
      ++calls;
      double a = p[0] - 2., b = p[1] - p[0];
      return a * a + 4. * b * b;
   }
   double Up() const override { return 1.; }
};

int main() {
   using namespace ROOT::Minuit2;
   Fit f;
   MnUserParameterState start;
   start.Add("x", 0., 0.1);
   start.Add("y", 1., 0.1);
   auto min = MnMigrad(f, start)();
   if (!min.IsValid() || min.HasReachedCallLimit()) return 1;
   MnHesse{}(f, min);
   if (!min.IsValid() || !min.HasAccurateCovar()) return 2;
   auto interval = MnMinos(f, min).Minos(0);
   if (!interval.LowerValid() || !interval.UpperValid()) return 3;
   const double x = min.UserState().Value(0);
   // Optimizing over y gives y = x and a profile of (x - 2)^2.
   if (std::abs(x + interval.Lower() - 1.) > 0.01 ||
       std::abs(x + interval.Upper() - 3.) > 0.01) return 4;
   std::cout << x << " " << min.Edm() << " " << f.calls << "\n";
}
```

With a full ROOT installation, compile the example as `fit.cxx` with `c++ $(root-config --cflags) fit.cxx $(root-config --libs) -lMinuit2 -o fit`. Run `./fit`. For standalone Minuit2 use its CMake target in the project's build. A wrapper such as `ROOT::Math::Minimizer` has its own status codes and options. Check those as well as the method return value.

- Use the external indices from the user state for user-facing quantities. Internal free-parameter indices change when parameters are fixed or released. External bounds introduce nonlinear transformations. Confirm the gradient convention before implementing analytic derivatives.
- Check `IsAboveMaxEdm()`, `HasReachedCallLimit()`, `HasAccurateCovar()`, `HasMadePosDefCovar()`, `HesseFailed()`, the EDM value and independent FCN count. An FCN shared across threads needs thread-safe accounting.
- `MnMinos` reports both sides, including limit flags and failures. A fallback number on a failed side is insufficient evidence for an interval. Check the size of the result from `MnContours`. A partial result can be nonempty.
- Use the version's actual headers. When a status is unavailable, state that explicitly and keep the reproducer, settings and relevant log output.
