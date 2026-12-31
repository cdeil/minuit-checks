#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MinosError.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>

namespace ROOT::Minuit2::ContourTrial {
bool TraceEnabled()
{
   static const bool enabled = std::getenv("MINUIT_CONTOUR_TRACE") != nullptr;
   return enabled;
}

void Trace(const char *stage, unsigned vertices, unsigned calls)
{
   if (TraceEnabled())
      std::fprintf(stderr, "stage %s %u %u\n", stage, vertices, calls);
}

void TraceMinimum(const char *stage, const FunctionMinimum &m, double target)
{
   if (TraceEnabled())
      std::fprintf(stderr, "min %s %d %d %d %d %d %.9g %.9g %d\n", stage, m.IsValid(),
                   m.IsAboveMaxEdm(), m.HasReachedCallLimit(), m.HasValidParameters(),
                   m.HasAccurateCovar(), m.Edm(), m.Fval() - target, m.NFcn());
}

void TraceCross(const char *stage, const MnCross &cross, unsigned index)
{
   if (TraceEnabled())
      std::fprintf(stderr, "cross %s %u %d %d %d %d %u\n", stage, index, cross.IsValid(),
                   cross.AtLimit(), cross.AtMaxFcn(), cross.NewMinimum(), cross.NFcn());
}

void TraceVertex(const char *origin, double x, double y, double value, double minimum, double up)
{
   if (TraceEnabled())
      std::fprintf(stderr, "vertex %s %.12g %.12g %.9g\n", origin, x, y, (value - minimum) / up);
}

void TraceMinos(const MinosError &error)
{
   if (TraceEnabled())
      std::fprintf(stderr, "minos %d %d %d %d %d %d\n", error.LowerValid(), error.UpperValid(),
                   error.AtLowerMaxFcn(), error.AtUpperMaxFcn(), error.LowerNewMin(), error.UpperNewMin());
}
}
