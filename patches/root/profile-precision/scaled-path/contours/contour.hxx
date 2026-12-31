#ifndef MINUIT_CONTOUR_CONTINUATION_H
#define MINUIT_CONTOUR_CONTINUATION_H

#include "continuation.hxx"
#include "trace.hxx"

#include <array>
#include <cstdlib>
#include <limits>
#include <optional>
#include <string_view>

namespace ROOT::Minuit2::ContourTrial {

using ContinuationTrial::Axis;
using ContinuationTrial::Cholesky;
using ContinuationTrial::Dot;
using ContinuationTrial::Matrix;
using ContinuationTrial::Search;
using ContinuationTrial::Spot;
using ContinuationTrial::Vector;
using ContinuationTrial::infinity;

using Pair = std::array<double, 2>;

struct Conditional {
   std::vector<unsigned> fixed;
   std::vector<unsigned> nuisance;
   Matrix slopes;
   Matrix basis;
   Matrix coordinates;
};

struct Sample {
   double t;
   Spot spot;
   double lower;
   double upper;
};

struct Anchor {
   Pair plotted;
   Vector full;
   bool corrected;
};

std::string_view Mode()
{
   const char *selected = std::getenv("MINUIT_CONTOUR_MODE");
   return selected ? selected : "";
}

unsigned RecoveryLimit(unsigned maxCalls, unsigned points, unsigned dimensions)
{
   const unsigned normal = std::min(maxCalls, 100u + points * (32u + 12u * dimensions));
   const char *selected = std::getenv("MINUIT_CONTOUR_TRIAL_CAP");
   if (!selected)
      return normal;
   char *end = nullptr;
   const unsigned long cap = std::strtoul(selected, &end, 10);
   return end != selected && *end == '\0' ? std::min<unsigned long>(normal, cap) : normal;
}

class Recovery {
public:
   Recovery(const FCNBase &function, const FunctionMinimum &minimum,
            unsigned px, unsigned py, unsigned points, unsigned maxCalls)
      : fParent(minimum.UserState()),
        fIndices{px, py},
        fUp(function.Up()),
        fEpsilon(fParent.Precision().Eps()),
        fTarget(minimum.Fval() + fUp),
        fCap(RecoveryLimit(maxCalls, points, fParent.VariableParameters())),
        fMode(Mode()),
        fSearch{function, fParent, fUp, fEpsilon, fTarget, 0., 0., px, fCap,
                false, false, true, true, false, 0., 0., false}
   {
      const auto n = fParent.VariableParameters();
      const double eta = fSearch.Noise(minimum.Fval());
      fEnabled = (fMode == "axial" || fMode == "chord" || fMode == "chord-fast" ||
                  fMode == "prefer" || Checked() || fMode == "radial" || fMode == "radial-refit" ||
                  fMode == "radial-fallback") &&
                 fEpsilon >= 1.e-8 && std::isfinite(fEpsilon) && fUp > 0. &&
                 std::isfinite(eta) && eta <= .003 * fUp && n >= 2 && n <= 7 &&
                 fParent.CovarianceStatus() == 3 && px != py && fParent.Covariance().Nrow() == n;
   }

   ~Recovery()
   {
      if (fEnabled && TraceEnabled())
         std::fprintf(stderr, "recovery-budget %u %u %u %u\n",
                      fSearch.calls, fReported, fCap, fSearch.nonfinite);
   }

   bool Enabled() const { return fEnabled; }
   bool Fast() const { return (fMode == "chord-fast" || fMode == "prefer" || Checked()) && fChanged; }
   bool Prefer() const { return (fMode == "prefer" || Checked()) && fChanged && fParent.VariableParameters() > 2; }
   bool Used() const { return fChanged; }
   bool Checked() const { return fMode == "checked" || fMode == "checked-refit"; }
   bool CanAxis() const { return fEnabled && fMode != "radial-fallback"; }
   bool CanInsert() const { return fEnabled && fMode != "axial" && fMode != "radial-fallback"; }
   bool CanRadial() const
   {
      return fEnabled && (fMode == "radial" || fMode == "radial-refit" || fMode == "radial-fallback" ||
                          fMode == "checked-refit");
   }

   void SetBudget(unsigned left)
   {
      fSearch.limit = std::min(fCap, fSearch.calls + left);
   }

   unsigned NewCalls()
   {
      const unsigned calls = fSearch.calls - fReported;
      fReported += calls;
      return calls;
   }

   void Remember(Pair xy, const Vector &p, bool corrected)
   {
      if (!Enabled() || !Finite(p))
         return;
      if (p[fIndices[0]] != xy[0] || p[fIndices[1]] != xy[1])
         return;
      fAnchors.push_back({xy, p, corrected});
   }

   std::optional<Spot> AxisPoint(unsigned fixed, double value, const Vector &start)
   {
      if (!Ready())
         return std::nullopt;
      const auto conditional = MakeConditional({fixed});
      if (!conditional)
         return std::nullopt;
      auto spot = Profile(*conditional, {value}, Finite(start) ? start : fSearch.root);
      const bool good = spot && std::abs(spot->value - fTarget) <= .015 * fUp;
      if (TraceEnabled())
         std::fprintf(stderr, "repair axial %u %d %.8g %u\n", fixed, good,
                      spot ? (spot->value - fTarget) / fUp : infinity, fSearch.calls - fReported);
      if (!good || fRecentered)
         return std::nullopt;
      fChanged = true;
      return spot;
   }

   std::optional<Sample> Insert(Pair a, Pair b, Pair middle, Pair direction, double weight)
   {
      if (!CanInsert() || !Ready() || fRecentered)
         return std::nullopt;
      if (!fBoth)
         fBoth = MakeConditional({fIndices[0], fIndices[1]});
      if (!fBoth)
         return std::nullopt;
      const auto *p = Find(a);
      const auto *q = Find(b);
      Vector guess = fSearch.root;
      if (p && q) {
         for (unsigned i = 0; i < guess.size(); ++i)
            guess[i] = weight * p->full[i] + (1. - weight) * q->full[i];
      } else if (p || q) {
         guess = (p ? p : q)->full;
      }
      auto found = Walk(*fBoth, middle, direction, std::move(guess), false);
      if (TraceEnabled())
         std::fprintf(stderr, "repair insert %d %.8g %u\n", bool(found),
                      found ? (found->spot.value - fTarget) / fUp : infinity, fSearch.calls - fReported);
      fChanged |= bool(found);
      return found;
   }

   bool Check(const std::vector<std::pair<double, double>> &points)
   {
      if (!Ready())
         return false;
      if (!fBoth)
         fBoth = MakeConditional({fIndices[0], fIndices[1]});
      if (!fBoth)
         return false;
      for (const auto &[x, y] : points) {
         const auto *anchor = Find({x, y});
         if (anchor && anchor->corrected)
            continue;
         const auto spot = Profile(*fBoth, {x, y}, anchor ? anchor->full : fSearch.root);
         const bool acceptable = spot && std::abs(spot->value - fTarget) + fSearch.Noise(spot->value) <= .02 * fUp;
         if (TraceEnabled())
            std::fprintf(stderr, "repair validate %d %.8g %u\n", acceptable,
                         spot ? (spot->value - fTarget) / fUp : infinity, fSearch.calls - fReported);
         if (!acceptable)
            return false;
      }
      return true;
   }

   std::vector<std::pair<double, double>> Radial(unsigned npoints)
   {
      std::vector<std::pair<double, double>> result;
      if (!CanRadial() || !Ready())
         return result;
      if (!fBoth)
         fBoth = MakeConditional({fIndices[0], fIndices[1]});
      if (!fBoth)
         return result;
      const auto &cov = fParent.Covariance();
      const auto x = fParent.IntOfExt(fIndices[0]);
      const auto y = fParent.IntOfExt(fIndices[1]);
      const double ax = std::sqrt(cov(x, x));
      const double ay = cov(x, y) / ax;
      const double by = std::sqrt(cov(y, y) - ay * ay);
      const Pair start{fCenter.coordinates[fIndices[0]], fCenter.coordinates[fIndices[1]]};
      const double pi = std::acos(-1.);
      Vector guess = fSearch.root;
      for (unsigned i = 0; i < npoints; ++i) {
         const double angle = pi + 2. * pi * i / npoints;
         const Pair direction{ax * std::cos(angle), ay * std::cos(angle) + by * std::sin(angle)};
         auto point = Walk(*fBoth, start, direction, guess, true);
         if (!point) {
            result.clear();
            break;
         }
         const auto &p = point->spot.coordinates;
         const auto x = p[fIndices[0]];
         const auto y = p[fIndices[1]];
         result.emplace_back(x, y);
         guess = p;
      }
      if (TraceEnabled())
         std::fprintf(stderr, "repair radial %zu %u\n", result.size(), fSearch.calls - fReported);
      return result;
   }

private:
   bool Finite(const Vector &p) const
   {
      return p.size() == fParent.MinuitParameters().size() &&
             std::all_of(p.begin(), p.end(), [](double value) { return std::isfinite(value); });
   }

   const Anchor *Find(Pair xy) const
   {
      for (const auto &anchor : fAnchors)
         if (anchor.plotted == xy)
            return &anchor;
      return nullptr;
   }

   bool Ready()
   {
      if (!fEnabled || fStopped || fSearch.calls >= fSearch.limit)
         return false;
      if (fVerified)
         return true;
      fSearch.root = fParent.Params();
      const auto &cov = fParent.Covariance();
      const unsigned n = fParent.VariableParameters();
      Matrix full(n, Vector(n));
      for (unsigned i = 0; i < n; ++i) {
         const unsigned external = fParent.ExtOfInt(i);
         const auto &p = fParent.Parameter(external);
         fSearch.axes.push_back({external, p.HasLowerLimit() ? p.LowerLimit() : -infinity,
                                  p.HasUpperLimit() ? p.UpperLimit() : infinity});
         for (unsigned j = 0; j < n; ++j)
            full[i][j] = cov(i, j);
      }
      const auto factor = Cholesky(full);
      const auto centre = fSearch.Evaluate(fSearch.root);
      if (!factor || !centre) {
         fStopped = true;
         return false;
      }
      const double eta = fSearch.Noise(centre->value);
      auto verified = fSearch.Correct(*centre, fSearch.Expand(*factor, {}), true);
      fVerified = verified && std::abs(centre->value - fParent.Fval()) <= 2. * eta &&
                  centre->value - verified->value <= std::max(.003 * fUp, 4. * eta);
      const double recenterAllowance = fMode == "checked-refit" ? .02 * fUp : .01 * fUp;
      const bool canRecenter = fMode == "radial-refit" || fMode == "checked-refit";
      if (verified && !fVerified && canRecenter && std::abs(centre->value - fParent.Fval()) <= 2. * eta &&
          centre->value - verified->value <= recenterAllowance) {
         fVerified = true;
         fRecentered = true;
         fTarget = verified->value + fUp;
         fSearch.root = verified->coordinates;
      }
      fStopped = !fVerified;
      if (fVerified) {
         fCenter = *verified;
         fTargetLow = verified->value + fUp - eta - verified->uncertainty;
         fTargetHigh = verified->value + fUp + eta;
      }
      if (TraceEnabled())
         std::fprintf(stderr, "repair parent %d %.8g %u\n", fVerified,
                      verified ? (centre->value - verified->value) / fUp : infinity, fSearch.calls - fReported);
      return fVerified;
   }

   std::optional<Conditional> MakeConditional(std::vector<unsigned> fixed) const
   {
      Conditional result;
      result.fixed = std::move(fixed);
      const auto &cov = fParent.Covariance();
      const auto first = fParent.IntOfExt(result.fixed[0]);
      const bool two = result.fixed.size() == 2;
      const auto second = two ? fParent.IntOfExt(result.fixed[1]) : first;
      const double xx = cov(first, first);
      const double yx = two ? cov(second, first) : 0.;
      const double yy = two ? cov(second, second) - yx * yx / xx : 1.;
      if (!(xx > 0. && yy > 0.))
         return std::nullopt;
      for (unsigned i = 0; i < fSearch.axes.size(); ++i) {
         if (i == first || i == second)
            continue;
         result.nuisance.push_back(i);
         const double by = two ? (cov(i, second) - cov(i, first) * (yx / xx)) / yy : 0.;
         const double bx = (cov(i, first) - by * yx) / xx;
         result.slopes.push_back({bx, by});
      }
      const auto n = result.nuisance.size();
      Matrix conditional(n, Vector(n));
      for (unsigned i = 0; i < n; ++i) {
         for (unsigned j = 0; j <= i; ++j) {
            const auto ni = result.nuisance[i];
            const auto nj = result.nuisance[j];
            conditional[i][j] = cov(ni, nj) - result.slopes[i][0] * cov(first, nj) -
                                result.slopes[i][1] * cov(second, nj);
            conditional[j][i] = conditional[i][j];
         }
      }
      const auto factor = Cholesky(conditional);
      if (!factor)
         return std::nullopt;
      result.basis = fSearch.Expand(*factor, result.nuisance);
      Matrix coordinates(n, Vector(n));
      for (unsigned i = 0; i < n; ++i) {
         Vector v(n);
         for (unsigned j = 0; j < n; ++j) {
            double rhs = i == j;
            for (unsigned k = 0; k < j; ++k)
               rhs -= v[k] * (*factor)[k][j];
            v[j] = rhs / (*factor)[j][j];
         }
         coordinates[i][i] = 1. / std::sqrt(Dot(v, v));
      }
      result.coordinates = fSearch.Expand(coordinates, result.nuisance);
      return result;
   }

   std::optional<Spot> Profile(const Conditional &conditional, const Vector &fixed, const Vector &guess)
   {
      Vector p = guess;
      for (unsigned i = 0; i < conditional.nuisance.size(); ++i) {
         const auto external = fSearch.axes[conditional.nuisance[i]].external;
         for (unsigned j = 0; j < fixed.size(); ++j)
            p[external] += conditional.slopes[i][j] * (fixed[j] - guess[conditional.fixed[j]]);
      }
      for (unsigned j = 0; j < fixed.size(); ++j)
         p[conditional.fixed[j]] = fixed[j];
      fSearch.Clamp(p);
      auto start = fSearch.Evaluate(std::move(p));
      if (!start || conditional.basis.empty())
         return start;
      fSearch.coordinateDirections = conditional.coordinates;
      return fSearch.Correct(std::move(*start), conditional.basis);
   }

   std::optional<Sample> Walk(const Conditional &conditional, Pair origin, Pair direction,
                              Vector guess, bool radial)
   {
      Vector along(fSearch.root.size());
      along[fIndices[0]] = direction[0];
      along[fIndices[1]] = direction[1];
      Vector anchor = fSearch.root;
      anchor[fIndices[0]] = origin[0];
      anchor[fIndices[1]] = origin[1];
      const double extent = fSearch.Extent(anchor, along, 1., 4.);
      if (!(extent > 0.) || !std::isfinite(extent) ||
          !std::isfinite(direction[0]) || !std::isfinite(direction[1]))
         return std::nullopt;
      std::vector<Sample> samples;
      samples.reserve(18);
      auto evaluate = [&](double t) {
         const Sample *near = nullptr;
         for (const auto &point : samples)
            if (!near || std::abs(point.t - t) < std::abs(near->t - t))
               near = &point;
         const Vector plotted{origin[0] + t * direction[0], origin[1] + t * direction[1]};
         auto at = Profile(conditional, plotted, near ? near->spot.coordinates : guess);
         if (!at)
            return false;
         const double eta = fSearch.Noise(at->value);
         if (at->value + eta < fTarget - fUp - std::max(.01 * fUp, 4. * eta)) {
            fStopped = true;
            return false;
         }
         const double low = at->value - at->uncertainty - eta;
         const double high = at->value + eta;
         samples.push_back({t, std::move(*at), low, high});
         return true;
      };
      if (radial) {
         const double noise = fSearch.Noise(fCenter.value);
         samples.push_back({0., fCenter, fCenter.value - fCenter.uncertainty - noise, fCenter.value + noise});
      } else if (!evaluate(0.)) {
         return std::nullopt;
      }
      if (samples.front().upper >= fTargetLow)
         return std::nullopt;
      double t = std::min(radial ? 1. : .20, extent);
      std::vector<double> failed;
      for (unsigned iteration = 0; iteration < 15; ++iteration) {
         if (!evaluate(t)) {
            if (!radial || fStopped || fMode != "checked-refit")
               return std::nullopt;
            failed.push_back(t);
            const auto nearest = std::min_element(samples.begin(), samples.end(), [&](const Sample &a, const Sample &b) {
               return std::abs(a.t - t) < std::abs(b.t - t);
            });
            if (std::abs(t - nearest->t) < .003)
               return std::nullopt;
            t = .5 * (t + nearest->t);
            continue;
         }
         const Sample *inside = &samples.front();
         const Sample *outside = nullptr;
         const Sample *best = &samples.front();
         for (const auto &point : samples) {
            if (point.upper < fTargetLow && point.t > inside->t)
               inside = &point;
            if (point.lower > fTargetHigh && (!outside || point.t < outside->t))
               outside = &point;
            if (std::abs(point.spot.value - fTarget) < std::abs(best->spot.value - fTarget))
               best = &point;
         }
         if (outside && outside->t < inside->t)
            return std::nullopt;
         const double width = .035 * std::max(radial ? .5 : .35, best->t);
         const double residual = std::abs(best->spot.value - fTarget);
         const double levelTolerance = std::max(.005 * fUp, 3. * fSearch.Noise(best->spot.value));
         if (outside && outside->t - inside->t <= width && best->t >= inside->t &&
             best->t <= outside->t && best->t > 0. && residual <= levelTolerance)
            return *best;
         double next = 2. * t;
         if (outside) {
            const double span = outside->t - inside->t;
            next = (fTarget - inside->spot.value) / (outside->spot.value - inside->spot.value);
            next = inside->t + std::clamp(next, .12, .88) * span;
         }
         if (best->t > 0. && residual < .012 * fUp) {
            const double flank = .48 * width;
            if (inside->t < best->t - flank)
               next = std::max(0., best->t - flank);
            else if (!outside || outside->t > best->t + flank)
               next = best->t + flank;
         }
         const auto seen = [&](double proposed) {
            const auto close = [&](double sampled) { return std::abs(sampled - proposed) < 1.e-8; };
            return std::any_of(failed.begin(), failed.end(), close) ||
                   std::any_of(samples.begin(), samples.end(), [&](const Sample &p) { return close(p.t); });
         };
         next = std::min(next, extent);
         if (seen(next)) {
            if (outside)
               next = .5 * (inside->t + outside->t);
            else if (!failed.empty())
               next = .5 * (inside->t + failed.back());
         }
         if (!(next > 0.) || seen(next))
            return std::nullopt;
         t = next;
      }
      return std::nullopt;
   }

   const MnUserParameterState &fParent;
   const std::array<unsigned, 2> fIndices;
   const double fUp;
   const double fEpsilon;
   double fTarget;
   const unsigned fCap;
   const std::string_view fMode;
   Search fSearch;
   bool fEnabled = false;
   bool fVerified = false;
   bool fStopped = false;
   bool fChanged = false;
   bool fRecentered = false;
   unsigned fReported = 0;
   double fTargetLow;
   double fTargetHigh;
   Spot fCenter;
   std::optional<Conditional> fBoth;
   std::vector<Anchor> fAnchors;
};
}
#endif
