// MIGRAD on convex quadratic functions in a box. One line per fit, and one per parameter with "detail".
// usage: box PROBLEMS STRATEGY GRADIENT(0|1) [detail | check | trace SEED [LEVEL]]
// "check" reads and validates the whole file and runs no fit.
//
// The problem file has format version 2 (see boxio.py): magic, version, number of records, then the records.
// Every number that sets a size is validated before it is used, so a wrong or damaged file cannot cause a large
// allocation. Any invalid input ends the program with status 2 and a message with file, record and byte offset.
#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnMigrad.h"
#include "Minuit2/MnPrint.h"
#include "Minuit2/MnUserParameterState.h"
#include <algorithm>
#include <cerrno>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <new>
#include <string>
#include <vector>
using namespace ROOT::Minuit2;
struct Fcn : FCNBase {
   unsigned n = 0;
   int seed = 0;
   double low = 0;
   std::vector<double> A, c, lo, up, x0, xm;
   bool gradient = false, trace = false;
   mutable long calls = 0, ngrad = 0;
   std::vector<double> Grad(const std::vector<double> &p) const
   {
      std::vector<double> g(n);
      for (unsigned i = 0; i < n; ++i)
         for (unsigned j = 0; j < n; ++j)
            g[i] += A[i * n + j] * (p[j] - c[j]);
      return g;
   }
   double Value(const std::vector<double> &p) const
   {
      const auto g = Grad(p);
      double s = 0;
      for (unsigned i = 0; i < n; ++i)
         s += g[i] * (p[i] - c[i]);
      return 0.5 * s;
   }
   double operator()(const std::vector<double> &p) const override
   {
      ++calls;
      return Value(p);
   }
   bool HasGradient() const override { return gradient; }
   std::vector<double> Gradient(const std::vector<double> &p) const override
   {
      ++ngrad;
      return Grad(p);
   }
   double Up() const override { return 1.; }
};

// Limits of the file format. The experiment uses 2 to 11 parameters.
static const unsigned kMaxDim = 64;
static const std::uint32_t kVersion = 2, kMaxRecords = 1000000;
static const double kMaxSeed = 2147483647.;

// Reads the problem file record by record. Every failure is fatal: the program must never go on with a record that it
// does not understand.
class Reader {
public:
   Reader(const char *name) : fName(name), fFile(std::fopen(name, "rb"))
   {
      if (!fFile)
         Fail(std::string("cannot open the file: ") + std::strerror(errno));
      unsigned char head[16];
      if (std::fread(head, 1, 16, fFile) != 16)
         Fail("the file is too short for the header");
      if (std::memcmp(head, "MNBOXPRB", 8) != 0)
         Fail("wrong magic, this is not a problem file of format version 2 (an old file has to be generated again)");
      std::uint32_t version, count;
      std::memcpy(&version, head + 8, 4);
      std::memcpy(&count, head + 12, 4);
      if (version != kVersion)
         Fail("format version " + std::to_string(version) + ", this program reads version " + std::to_string(kVersion));
      if (count > kMaxRecords)
         Fail("the header claims " + std::to_string(count) + " records, more than the maximum");
      fCount = count;
      fOffset = 16;
   }
   ~Reader()
   {
      if (fFile)
         std::fclose(fFile);
   }
   Reader(const Reader &) = delete;
   Reader &operator=(const Reader &) = delete;
   std::uint32_t Count() const { return fCount; }
   // Fills fcn with the next problem. Returns false after the last record, if the file ends exactly there.
   bool Next(Fcn &fcn)
   {
      if (fRecord == fCount) {
         if (std::fgetc(fFile) != EOF)
            Fail("data after the last record");
         return false;
      }
      fStart = fOffset;
      double head[3];
      Get(head, 3, "the record header");
      // validate as double, before any conversion to an integer: the conversion of NaN, infinity or an out-of-range
      // value is undefined behaviour
      if (!(std::isfinite(head[0]) && head[0] >= 1 && head[0] <= kMaxDim && head[0] == std::floor(head[0])))
         Fail("the dimension " + Number(head[0]) + " is not an integer from 1 to " + std::to_string(kMaxDim));
      if (!std::isfinite(head[1]))
         Fail("the minimum " + Number(head[1]) + " is not finite");
      if (!(std::isfinite(head[2]) && head[2] >= 0 && head[2] <= kMaxSeed && head[2] == std::floor(head[2])))
         Fail("the seed " + Number(head[2]) + " is not an integer from 0 to 2147483647");
      const unsigned n = static_cast<unsigned>(head[0]);
      fcn.n = n;
      fcn.low = head[1];
      fcn.seed = static_cast<int>(head[2]);
      // n is at most kMaxDim, so n * n is at most 4096 and cannot overflow
      const std::size_t nn = static_cast<std::size_t>(n) * n;
      fcn.A.assign(nn, 0.);
      Get(fcn.A.data(), nn, "the matrix");
      for (auto *v : {&fcn.c, &fcn.lo, &fcn.up, &fcn.x0, &fcn.xm}) {
         v->assign(n, 0.);
         Get(v->data(), n, "a vector");
      }
      for (std::size_t i = 0; i < nn; ++i)
         if (!std::isfinite(fcn.A[i]))
            Fail("the matrix has an element that is not finite");
      for (unsigned i = 0; i < n; ++i) {
         if (!std::isfinite(fcn.c[i]) || !std::isfinite(fcn.x0[i]) || !std::isfinite(fcn.xm[i]))
            Fail("centre, start or minimum of parameter " + std::to_string(i) + " is not finite");
         // a missing limit is -infinity below or +infinity above; nothing else that is not finite is allowed
         const double lo = fcn.lo[i], up = fcn.up[i];
         if (std::isnan(lo) || std::isnan(up) || lo == HUGE_VAL || up == -HUGE_VAL || lo > up)
            Fail("invalid limits of parameter " + std::to_string(i) + ": " + Number(lo) + ", " + Number(up));
         if (fcn.x0[i] < lo || fcn.x0[i] > up || fcn.xm[i] < lo || fcn.xm[i] > up)
            Fail("start or minimum of parameter " + std::to_string(i) + " is outside its limits");
      }
      ++fRecord;
      return true;
   }

private:
   static std::string Number(double x)
   {
      char buffer[40];
      std::snprintf(buffer, sizeof buffer, "%.17g", x);
      return buffer;
   }
   void Get(double *to, std::size_t count, const char *what)
   {
      const std::size_t got = std::fread(to, 8, count, fFile);
      if (got != count)
         Fail(std::string("the file ends inside ") + what + " (truncated)");
      fOffset += 8 * static_cast<long long>(count);
   }
   [[noreturn]] void Fail(const std::string &what) const
   {
      // the byte offset is where the record starts
      std::fprintf(stderr, "box: %s: record %u of %u at byte %lld: %s\n", fName.c_str(), fRecord, fCount, fStart, what.c_str());
      std::exit(2);
   }
   std::string fName;
   std::FILE *fFile = nullptr;
   std::uint32_t fCount = 0, fRecord = 0;
   long long fOffset = 0, fStart = 0;
};

[[noreturn]] static void Usage(const char *what)
{
   std::fprintf(stderr, "box: %s\nusage: box PROBLEMS STRATEGY(0|1|2) GRADIENT(0|1) [detail | check | trace SEED [LEVEL]]\n", what);
   std::exit(2);
}
// An integer argument within [low, high]. atoi would turn garbage into 0.
static int Integer(const char *text, int low, int high, const char *name)
{
   char *end = nullptr;
   errno = 0;
   const long value = std::strtol(text, &end, 10);
   if (errno || end == text || *end != 0 || value < low || value > high)
      Usage((std::string("invalid ") + name + ": " + text).c_str());
   return static_cast<int>(value);
}

static int Run(int argc, char **argv);
int main(int argc, char **argv)
{
   try {
      return Run(argc, argv);
   } catch (const std::bad_alloc &) {
      std::fprintf(stderr, "box: out of memory\n");
      return 3;
   } catch (const std::exception &e) {
      std::fprintf(stderr, "box: %s\n", e.what());
      return 3;
   }
}
static int Run(int argc, char **argv)
{
   if (argc < 4 || argc > 7)
      Usage("wrong number of arguments");
   const int strategy = Integer(argv[2], 0, 2, "strategy");
   const int gradient = Integer(argv[3], 0, 1, "gradient");
   const std::string mode = argc > 4 ? argv[4] : "";
   if (mode != "" && mode != "detail" && mode != "check" && mode != "trace")
      Usage(("unknown mode: " + mode).c_str());
   if ((mode == "trace") != (argc > 5))
      Usage("trace needs a seed, and only trace takes one");
   const int show = argc > 5 ? Integer(argv[5], 0, 2147483647, "seed") : -1, level = argc > 6 ? Integer(argv[6], -1, 4, "level") : 3;
   Reader reader(argv[1]);
   if (mode == "check") {
      Fcn fcn;
      unsigned low = kMaxDim, high = 0;
      while (reader.Next(fcn)) {
         low = std::min(low, fcn.n);
         high = std::max(high, fcn.n);
      }
      std::printf("ok %u records, dimensions %u to %u\n", reader.Count(), reader.Count() ? low : 0, high);
      return 0;
   }
   for (;;) {
      Fcn fcn;
      fcn.gradient = gradient;
      if (!reader.Next(fcn))
         break;
      const int k = fcn.seed;
      if (show >= 0 && k != show)
         continue;
      MnUserParameterState st;
      for (unsigned i = 0; i < fcn.n; ++i)
         st.Add("x" + std::to_string(i), fcn.x0[i], fcn.x0[i] != 0 ? 0.01 * std::fabs(fcn.x0[i]) : 0.1);
      for (unsigned i = 0; i < fcn.n; ++i)
         if (std::isfinite(fcn.lo[i]) && std::isfinite(fcn.up[i]))
            st.SetLimits(i, fcn.lo[i], fcn.up[i]);
         else if (std::isfinite(fcn.lo[i]))
            st.SetLowerLimit(i, fcn.lo[i]);
         else if (std::isfinite(fcn.up[i]))
            st.SetUpperLimit(i, fcn.up[i]);
      MnPrint::SetGlobalLevel(mode == "trace" ? level : -1);
      MnMigrad migrad(fcn, st, MnStrategy(static_cast<unsigned>(strategy)));
      const FunctionMinimum min = migrad();
      const auto x = min.UserState().Params();
      std::printf("F %d %d %u %.17g %.6g %.6g %ld %ld %d %d\n", k, int(min.IsValid()), fcn.n, fcn.Value(x) - fcn.low, fcn.low,
                  min.Edm(), fcn.calls, fcn.ngrad, min.UserState().CovarianceStatus(), int(min.States().size()));
      if (mode != "detail" && mode != "trace")
         continue;
      const auto g = fcn.Grad(x);
      const auto &s = min.States().back();
      for (unsigned i = 0; i < fcn.n; ++i) {
         const double g2 = s.Gradient().HasG2() ? s.Gradient().G2()(i) : NAN;
         std::printf("P %d %u %.17g %.6g %.6g %.17g %.6g %.6g %.6g %.6g\n", k, i, x[i], x[i] - fcn.lo[i], fcn.up[i] - x[i], fcn.xm[i], g[i],
                     fcn.A[i * fcn.n + i], s.Gradient().Grad()(i), g2);
      }
   }
   return 0;
}
