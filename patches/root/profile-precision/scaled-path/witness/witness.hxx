#ifndef BASIN_WITNESS_H
#define BASIN_WITNESS_H

#include <vector>

namespace ROOT::Minuit2::ContinuationTrial {

struct ConditionalWitness {
   std::vector<double> coordinates;
   double value;
};

inline thread_local std::vector<ConditionalWitness> *observedConditionals = nullptr;

struct WitnessScope {
   explicit WitnessScope(std::vector<ConditionalWitness> *sink) : previous(observedConditionals)
   {
      observedConditionals = sink;
   }
   ~WitnessScope() { observedConditionals = previous; }
   std::vector<ConditionalWitness> *previous;
};

}
#endif
