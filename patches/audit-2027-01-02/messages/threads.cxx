// Print levels and messages of minimizers in several threads.
//   threads levels      who sees which level
//   threads lines       are messages of several threads written as whole lines? (stderr to a file)
//   threads quiet       independent fits at print level 0, for ThreadSanitizer
//   threads fits        independent fits with different print levels, for ThreadSanitizer
//   threads filter      the same while another thread changes the filter and the prefix style
#include "Minuit2/Minuit2Minimizer.h"
#include "Minuit2/MnPrint.h"
#include "Math/Functor.h"
#include <atomic>
#include <cstdio>
#include <cstring>
#include <iostream>
#include <string>
#include <thread>
#include <vector>
using namespace ROOT::Minuit2;

static void fit(int level, int n)
{
   for (int i = 0; i < n; ++i) {
      Minuit2Minimizer m("migrad");
      m.SetPrintLevel(level);
      ROOT::Math::Functor f([](const double *x) { return 100 * (x[1] - x[0] * x[0]) * (x[1] - x[0] * x[0]) + (1 - x[0]) * (1 - x[0]); }, 2);
      m.SetFunction(f);
      m.SetVariable(0, "x", -1.2, .1);
      m.SetVariable(1, "y", 1, .1);
      m.Minimize();
      m.Hesse();
      double lo, up;
      m.GetMinosError(0, lo, up);
   }
}

int main(int argc, char **argv)
{
   std::string mode = argc > 1 ? argv[1] : "levels";
   if (mode == "levels") {
      MnPrint::SetGlobalLevel(3);
      std::thread([] { std::printf("main thread set 3, a new thread sees %d\n", MnPrint::GlobalLevel()); }).join();
      std::thread([] { MnPrint::SetGlobalLevel(1); }).join();
      std::printf("after another thread set 1, the main thread sees %d\n", MnPrint::GlobalLevel());
      std::vector<std::thread> t;
      std::atomic<int> bad{0};
      for (int level : {-1, 0, 1, 2, 3, 4})
         t.emplace_back([level, &bad] {
            for (int i = 0; i < 100000; ++i) {
               int prev = MnPrint::SetGlobalLevel(level);
               MnPrint p("x");
               bad += p.Level() != level;
               MnPrint::SetGlobalLevel(prev);
            }
         });
      for (auto &x : t) x.join();
      std::printf("6 threads with different levels: %d wrong levels in 600000 objects\n", bad.load());
   } else if (mode == "lines") {
      std::vector<std::thread> t;
      for (int k = 0; k < 4; ++k)
         t.emplace_back([k] {
            MnPrint p("Thread", 3);
            for (int i = 0; i < 20000; ++i) p.Warn("message of thread", k, "end");
         });
      for (auto &x : t) x.join();
   } else {
      std::cout.setstate(std::ios::failbit);
      std::atomic<bool> stop{false};
      std::thread other;
      if (mode == "filter")
         other = std::thread([&] {
            for (int i = 0; !stop; ++i) {
               MnPrint::ShowPrefixStack(i % 2);
               MnPrint::AddFilter("MnHesse with a name that needs memory on the heap");
               MnPrint::ClearFilter();
            }
         });
      std::vector<std::thread> t;
      for (int k = 0; k < 4; ++k) t.emplace_back(fit, mode == "quiet" ? 0 : k, 100);
      for (auto &x : t) x.join();
      stop = true;
      if (other.joinable()) other.join();
   }
}
