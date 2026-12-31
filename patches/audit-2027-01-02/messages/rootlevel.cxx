// With ROOT libraries: gErrorIgnoreLevel is one variable for the whole process, and Minuit2Minimizer changes it.
#include "Math/Factory.h"
#include "Math/Functor.h"
#include "Math/Minimizer.h"
#include "TError.h"
#include <atomic>
#include <cstdio>
#include <memory>
#include <stdexcept>
#include <thread>

static std::atomic<int> gInfos{0};
static void count(int level, Bool_t, const char *loc, const char *)
{
   if (level >= gErrorIgnoreLevel && std::string(loc) == "Other") ++gInfos;
}
static std::unique_ptr<ROOT::Math::Minimizer> make(const ROOT::Math::IMultiGenFunction &f)
{
   std::unique_ptr<ROOT::Math::Minimizer> m(ROOT::Math::Factory::CreateMinimizer("Minuit2", "Migrad"));
   m->SetPrintLevel(0);
   m->SetFunction(f);
   m->SetVariable(0, "x", -1.2, .1);
   m->SetVariable(1, "y", 1, .1);
   return m;
}
int main()
{
   gErrorIgnoreLevel = kInfo;
   ROOT::Math::Functor f([](const double *x) { return 100 * (x[1] - x[0] * x[0]) * (x[1] - x[0] * x[0]) + (1 - x[0]) * (1 - x[0]); }, 2);
   make(f)->Minimize(); // load the library
   SetErrorHandler(count);
   std::atomic<bool> stop{false};
   std::thread fits([&] { while (!stop) make(f)->Minimize(); });
   const int n = 1000000;
   for (int i = 0; i < n; ++i) ::Info("Other", "message of the main thread");
   stop = true;
   fits.join();
   std::printf("messages of the main thread shown while another thread fits at print level 0: %d of %d\n", gInfos.load(), n);
   std::printf("gErrorIgnoreLevel before a fit whose function throws: %d\n", gErrorIgnoreLevel);
   ROOT::Math::Functor g([](const double *) -> double { throw std::runtime_error("no value"); }, 2);
   try { make(g)->Minimize(); } catch (std::exception &) {}
   std::printf("after it: %d\n", gErrorIgnoreLevel);
}
