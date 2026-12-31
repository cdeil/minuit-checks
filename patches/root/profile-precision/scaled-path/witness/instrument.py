import re
import sys
from pathlib import Path

base = Path(sys.argv[1])
p = Path("MnMinos.trial.cxx")
src = p.read_text()
needle = "   MnCross aopt = cross(para, xmid, xdir, toler, maxcalls);"
addition = """   if (std::getenv("BASIN_TRACE")) {
      std::fprintf(stderr, "minos %d %u %.17g %.17g %.17g", direction, par, fMinimum.Fval(), upar.Precision().Eps(), err);
      for (double value : upar.Params()) std::fprintf(stderr, " %.17g", value);
      std::fputc('\\n', stderr);
   }
"""
assert needle in src
seed_marker = "      double xdev = xunit * m(ind, i);"
assert seed_marker in src
seed_toggle = """
      if (const char *scale = std::getenv("BASIN_SEED_SCALE"))
         xdev *= std::strtod(scale, nullptr);"""
replacement = """
   std::vector<ContinuationTrial::ConditionalWitness> witnesses;
   MnCross aopt;
   {
      ContinuationTrial::WitnessScope scope(std::getenv("BASIN_PROBES") ? &witnesses : nullptr);
      aopt = cross(para, xmid, xdir, toler, maxcalls);
   }"""
src = src.replace(needle, addition + replacement)
src = src.replace(
    "par, direction, err, maxcalls))", "par, direction, err, maxcalls, witnesses))"
)
finish = "      aopt = *result;"
src = src.replace(
    finish,
    finish
    + """
   if (std::getenv("BASIN_SIDE_COUNTS"))
      std::fprintf(stderr, "result %d %u %u %d\\n", direction, par, aopt.NFcn(), aopt.IsValid());""",
)
Path("MnMinos.instrumented.cxx").write_text(
    src.replace(seed_marker, seed_marker + seed_toggle)
)
src = (base / "base/math/minuit2/src/MnFunctionCross.cxx").read_text()
needle = "namespace Minuit2 {"
addition = """
static void BasinCrossTrace(const FunctionMinimum &minimum)
{
   if (auto *sink = ContinuationTrial::observedConditionals)
      sink->push_back({minimum.UserState().Params(), minimum.Fval()});
   if (std::getenv("BASIN_TRACE")) {
      std::fprintf(stderr, "migrad %d %u %.17g", minimum.IsValid(), minimum.NFcn(), minimum.Fval());
      for (double value : minimum.UserState().Params()) std::fprintf(stderr, " %.17g", value);
      std::fputc('\\n', stderr);
   }
}
"""
src = '#include "witness.hxx"\n#include <cstdio>\n#include <cstdlib>\n' + src.replace(
    needle, needle + addition
)
src, n = re.subn(
    r"( +)(FunctionMinimum )?(min[012]) = migrad\(maxcalls, mgr_tlr\);",
    r"\g<0>\n\1BasinCrossTrace(\3);",
    src,
)
assert n == 5
Path("MnFunctionCross.instrumented.cxx").write_text(src)
src = "#include <fstream>\n#include <set>\n" + Path("oblique-wells.cxx").read_text()
src = src.replace(
    "   MnPrint::SetGlobalLevel(-1);",
    """   MnPrint::SetGlobalLevel(-1);
   std::set<int> selected;
   if (const char *path = std::getenv("BASIN_IDS")) {
      std::ifstream input(path);
      int id;
      while (input >> id) selected.insert(id);
      if (selected.empty()) return 2;
   }""",
)
src = src.replace(
    "if (only >= 0 && id != only)",
    "if ((only >= 0 && id != only) || (!selected.empty() && !selected.count(id)))",
)
src = src.replace("   bool single;", "   bool single;\n   mutable unsigned calls = 0;")
src = src.replace(
    "   mutable unsigned calls = 0;",
    """   mutable unsigned calls = 0;
   double warp = 1.;
   double remoteDistance = 0.;
   double remoteWidth = 0.;""",
)
src = src.replace("      const auto u =", "      auto u =")
src = src.replace(
    "      const auto s = T(0.5)",
    """      if (remoteWidth > 0.) {
         const T z = (u - T(remoteDistance)) / T(remoteWidth);
         const T inner = std::max(T(0), T(1) - z * z);
         const T w = inner * inner * inner;
         const T s = T(0.5) + u / (T(1) + u * u);
         const T d = u * u - T(1);
         const T q = T(skew) * u;
         const T local = T(barrier) * d * d * (T(1) + q + q * q) + (T(cost) - T(rate) * xx) * s;
         return T(offset) + xx + (T(1) - w) * local +
                w * (T(cost) - T(0.94) * xx + z * z) + T(weight) * v * v;
      }
      if (warp != 1. && u > T(0)) {
         // Integral of smoothstep on (0, h), followed by an affine stretch.
         const T h = T(0.3);
         const T s = u / h;
         const T transition = s < T(1) ? h * s * s * s * (T(1) - T(0.5) * s) : u - h / T(2);
         u += T(warp - 1.) * transition;
      }
      const auto s = T(0.5)""",
)
src = src.replace(
    "(level - f.cost) / (1. - f.rate)",
    "(level - f.cost) / (1. - (f.remoteWidth > 0. ? 0.94 : f.rate))",
)
src = src.replace(
    "      f.single = single;",
    """      f.single = single;
      if (const char *warp = std::getenv("BASIN_WARP"))
         f.warp = std::strtod(warp, nullptr);
      if (std::getenv("BASIN_REMOTE")) {
         f.remoteDistance = 1.5 + 0.5 * (id % 16);
         f.remoteWidth = std::ldexp(0.025, (id / 16) % 5);
      }""",
)
src = src.replace("override { return single", "override { ++calls; return single")
src = src.replace(
    "      MinosError e;",
    "      const unsigned parentCalls = f.calls;\n      MinosError e;",
)
src = src.replace('new_hi calls");', 'new_hi calls counted");')
src = src.replace(' %u\\n",', ' %u %u\\n",')
src = src.replace("e.NFcn());", "e.NFcn(), f.calls - parentCalls);")
needle = "      MnUserParameterState state;"
src = src.replace(
    needle,
    """      if (std::getenv("BASIN_TRACE") || std::getenv("BASIN_SIDE_COUNTS")) std::fprintf(stderr, "id %d\\n", id);
"""
    + needle,
)
Path("oblique-instrumented.cxx").write_text(src)

src = Path("continuation.hxx").read_text()
src = src.replace(
    '#include "Minuit2/FCNBase.h"',
    '#include "witness.hxx"\n#include "Minuit2/FCNBase.h"',
)
src = src.replace(
    "   unsigned calls = 0;",
    "   const std::vector<ConditionalWitness> &witnesses;\n   unsigned calls = 0;",
    1,
)
src = src.replace(
    "   std::optional<ProfilePoint> Walk()",
    '#include "challenge.inc"\n\n   std::optional<ProfilePoint> Walk()',
)
src = src.replace(
    "   unsigned calls = 0;",
    "   bool changedBranch = false;\n   bool triedEarly = false;\n   unsigned calls = 0;",
    1,
)
src = src.replace(
    "   double uncertainty = 0.;",
    "   double uncertainty = 0.;\n   double conditionalCurvature = infinity;",
)
src = src.replace(
    "      Spot spot;\n   };",
    "      Spot spot;\n      double curvature = infinity;\n   };",
    1,
)
src = src.replace(
    "return {true, clipped, predictedLoss, best};",
    "return {true, clipped, predictedLoss, best, curvature};",
)
src = src.replace(
    "         unsigned uncertain = 0;",
    "         unsigned uncertain = 0;\n         double minimumCurvature = infinity;",
)
src = src.replace(
    "            nearBound |= line.clipped;",
    "            if (!line.clipped) minimumCurvature = std::min(minimumCurvature, line.curvature / up);\n            nearBound |= line.clipped;",
)
src = src.replace(
    "            start.uncertainty = std::max(quiet, loss);",
    "            start.uncertainty = std::max(quiet, loss);\n            start.conditionalCurvature = minimumCurvature;",
)
src = src.replace(
    "      auto corrected = Correct(std::move(*start), directions);",
    """
      std::optional<Spot> corrected;
      if (scaledStop && !triedEarly && Enabled('P') && t >= 0.75 && calls < limit / 2) {
         triedEarly = true;
         const ProfilePoint preliminary{t, *start, -infinity, infinity};
         if (auto alternative = Challenger(preliminary, true)) {
            corrected = Correct(std::move(*alternative), directions, false, 0.25);
            if (corrected) {
               changedBranch = true;
               points.resize(1);
            }
         }
      }
      if (!corrected)
         corrected = Correct(std::move(*start), directions);""",
)
src = src.replace(
    "if (second && std::abs(closest->t - second->t)",
    "if (second && (!changedBranch || (closest->t > 0. && second->t > 0.)) && std::abs(closest->t - second->t)",
)
src = src.replace(
    "      for (unsigned iteration = 0; iteration < 15; ++iteration) {",
    "      for (unsigned iteration = 0; iteration < 15; ++iteration) {",
    1,
)
needle = """std::abs(best->spot.value - target) < std::max(0.005 * up, 3. * eta))
            return *best;"""
assert src.count(needle) == 1
replacement = """std::abs(best->spot.value - target) < std::max(0.005 * up, 3. * eta)) {
            const unsigned spent = calls;
            auto alternate = scaledStop ? Challenger(*best) : std::nullopt;
            if (std::getenv("BASIN_TRACE"))
               std::fprintf(stderr, "probe %u %u %d\\n", spent, calls - spent, bool(alternate));
            if (!alternate)
               return *best;
            const char *action = std::getenv("BASIN_ACTION");
            failure = "competing conditional point";
            if (!action || std::string_view(action) != "repair" || changedBranch)
               return std::nullopt;

            auto corrected = Correct(std::move(*alternate), directions, false, 0.25);
            if (!corrected)
               return std::nullopt;
            const double noise = Noise(corrected->value);
            if (corrected->value + noise >= targetLow)
               return std::nullopt;
            const double tAlternate = best->t;
            const double rise = std::max(0.1, (corrected->value - parent.Fval()) / up);
            const double lower = corrected->value - corrected->uncertainty - noise;
            const double upper = corrected->value + noise;
            points.resize(1);
            points.push_back({tAlternate, std::move(*corrected), lower, upper});
            t = std::min(tmax, tAlternate * std::clamp(1. / std::sqrt(rise), 1.1, 2.));
            if (t <= tAlternate)
               return std::nullopt;
            changedBranch = true;
            iteration = 0;
            continue;
         }"""
src = src.replace(needle, replacement)
src = src.replace(
    "const Matrix &basis, bool verifyParent = false)",
    "const Matrix &basis, bool verifyParent = false, double initialRadius = 0.)",
)
src = src.replace(
    "double radius = std::clamp(4. * std::sqrt(noise / up), 0.085, 0.25);",
    "double radius = std::max(initialRadius, std::clamp(4. * std::sqrt(noise / up), 0.085, 0.25));",
)
src = src.replace(
    "unsigned maxCalls)\n{",
    "unsigned maxCalls, const std::vector<ConditionalWitness> &witnesses)\n{",
)
src = src.replace(
    'std::getenv("MINUIT_CONTINUATION_LOG") != nullptr};',
    'std::getenv("MINUIT_CONTINUATION_LOG") != nullptr, witnesses};',
)
Path("continuation.instrumented.hxx").write_text(src)
p = Path("MnMinos.instrumented.cxx")
p.write_text(
    p.read_text().replace('"continuation.hxx"', '"continuation.instrumented.hxx"')
)
