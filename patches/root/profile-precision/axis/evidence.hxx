#ifndef MINUIT_AXIS_EVIDENCE_HXX
#define MINUIT_AXIS_EVIDENCE_HXX
#include <array>
#include <cmath>

namespace AxisStudy {
struct Record {
   unsigned parameter = 0;
   int direction = 0;
   bool atLimit = false;
   bool valid = false;
   double fixedCoordinate = 0.;
   double otherCoordinate = 0.;
   double rise = 0.;
};
struct Evidence {
   // Negative checks are lower-only. Positive checks are two-sided.
   double threshold = 0.;
   bool includeLimits = false;
   unsigned count = 0;
   std::array<Record, 4> axis;

   bool Observe(const Record &record)
   {
      axis[count++] = record;
      if (!record.valid || threshold == 0. || (record.atLimit && !includeLimits))
         return record.valid;
      if (threshold < 0.)
         return !(record.rise < 1. + threshold);
      return !(std::abs(record.rise - 1.) > threshold);
   }
};
inline thread_local Evidence evidence;
}
#endif
