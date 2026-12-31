#ifndef MINUIT_CONTINUATION_EXPERIMENT_H
#define MINUIT_CONTINUATION_EXPERIMENT_H

#include "Minuit2/FCNBase.h"
#include "Minuit2/FunctionMinimum.h"
#include "Minuit2/MnCross.h"
#include "Minuit2/MnUserParameterState.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <optional>
#include <string_view>
#include <vector>

namespace ROOT::Minuit2::ContinuationTrial {

using Vector = std::vector<double>;
using Matrix = std::vector<Vector>;

constexpr double infinity = std::numeric_limits<double>::infinity();

struct Axis {
   unsigned external;
   double lower;
   double upper;
};

struct Spot {
   Vector coordinates;
   double value;
   double uncertainty = 0.;
};

struct ProfilePoint {
   double t;
   Spot spot;
   double lower;
   double upper;
   bool atLimit = false;
};

double Dot(const Vector &a, const Vector &b)
{
   double result = 0.;
   for (unsigned i = 0; i < a.size(); ++i)
      result += a[i] * b[i];
   return result;
}

std::optional<Matrix> Cholesky(const Matrix &a)
{
   // Return the columns of the lower-triangular factor.
   const unsigned n = a.size();
   Matrix columns(n, Vector(n));
   for (unsigned i = 0; i < n; ++i) {
      for (unsigned j = 0; j <= i; ++j) {
         double value = a[i][j];
         for (unsigned k = 0; k < j; ++k)
            value -= columns[k][i] * columns[k][j];
         if (i == j) {
            if (!(value > 0.) || !std::isfinite(value))
               return std::nullopt;
            columns[j][i] = std::sqrt(value);
         } else {
            columns[j][i] = value / columns[j][j];
         }
      }
   }
   return columns;
}

struct Search {
   const FCNBase &function;
   const MnUserParameterState &parent;
   const double up;
   const double epsilon;
   const double target;
   const double tmax;
   const double signedScale;
   const unsigned profiled;
   const unsigned limit;
   const bool convex;
   const bool physicalLimit;
   const bool includeParentUncertainty;
   const bool scaledStop;
   const bool useConvexLevel;
   const double ridge;
   const double gradientError;
   const bool logging;
   unsigned calls = 0;
   unsigned nonfinite = 0;
   unsigned gradientCalls = 0;
   const char *failure = "uninitialized";
   std::vector<Axis> axes;
   std::vector<unsigned> nuisance;
   Vector root;
   Vector slope;
   Matrix allDirections;
   Matrix directions;
   Matrix coordinateDirections;
   std::vector<ProfilePoint> points;

   double Noise(double value) const
   {
      return epsilon * (std::abs(value) + up);
   }

   bool SetUp()
   {
      root = parent.Params();
      const auto &cov = parent.Covariance();
      const unsigned fixed = parent.IntOfExt(profiled);
      const unsigned n = parent.VariableParameters();
      if (target == parent.Fval() || fixed >= n || cov.Nrow() != n)
         return false;
      Matrix full(n, Vector(n));
      for (unsigned i = 0; i < n; ++i) {
         const unsigned external = parent.ExtOfInt(i);
         const auto &parameter = parent.Parameter(external);
         axes.push_back({external, parameter.HasLowerLimit() ? parameter.LowerLimit() : -infinity,
                         parameter.HasUpperLimit() ? parameter.UpperLimit() : infinity});
         for (unsigned j = 0; j < n; ++j)
            full[i][j] = cov(i, j);
         if (i != fixed)
            nuisance.push_back(i);
      }
      if (!std::isfinite(cov(fixed, fixed)) || !(cov(fixed, fixed) > 0.) ||
          (convex && nuisance.size() != 1))
         return false;

      const auto parentFactor = Cholesky(full);
      if (!parentFactor)
         return false;
      allDirections = Expand(*parentFactor, {});
      Matrix conditional(nuisance.size(), Vector(nuisance.size()));
      for (unsigned i = 0; i < nuisance.size(); ++i) {
         const unsigned ni = nuisance[i];
         slope.push_back(cov(ni, fixed) * signedScale / cov(fixed, fixed));
         for (unsigned j = 0; j < nuisance.size(); ++j) {
            const unsigned nj = nuisance[j];
            conditional[i][j] = cov(ni, nj) - cov(ni, fixed) * (cov(nj, fixed) / cov(fixed, fixed));
         }
      }
      const auto conditionalFactor = Cholesky(conditional);
      if (!conditionalFactor)
         return false;
      directions = Expand(*conditionalFactor, nuisance);
      Matrix coordinates(nuisance.size(), Vector(nuisance.size()));
      for (unsigned i = 0; i < nuisance.size(); ++i) {
         // The inverse of the conditional covariance determines axis curvatures.
         Vector v(nuisance.size());
         for (unsigned j = 0; j < nuisance.size(); ++j) {
            double b = i == j;
            for (unsigned k = 0; k < j; ++k)
               b -= v[k] * (*conditionalFactor)[k][j];
            v[j] = b / (*conditionalFactor)[j][j];
         }
         coordinates[i][i] = 1. / std::sqrt(Dot(v, v));
      }
      coordinateDirections = Expand(coordinates, nuisance);
      return true;
   }

   Matrix Expand(const Matrix &compact, const std::vector<unsigned> &indices) const
   {
      Matrix result(compact.size(), Vector(root.size()));
      for (unsigned i = 0; i < compact.size(); ++i)
         for (unsigned j = 0; j < compact[i].size(); ++j)
            result[i][axes[indices.empty() ? j : indices[j]].external] = compact[i][j];
      return result;
   }

   void Clamp(Vector &p) const
   {
      for (const auto &axis : axes)
         p[axis.external] = std::clamp(p[axis.external], axis.lower, axis.upper);
   }

   std::optional<Spot> Evaluate(Vector p)
   {
      if (calls >= limit)
         return std::nullopt;
      for (double value : p)
         if (!std::isfinite(value))
            return std::nullopt;
      const double value = function(p);
      ++calls;
      if (!std::isfinite(value)) {
         ++nonfinite;
         return std::nullopt;
      }
      return Spot{std::move(p), value};
   }

   double Extent(const Vector &p, const Vector &direction, double sign, double radius) const
   {
      for (const auto &axis : axes) {
         const double d = direction[axis.external] * sign;
         if (d > 0.)
            radius = std::min(radius, (axis.upper - p[axis.external]) / d);
         if (d < 0.)
            radius = std::min(radius, (axis.lower - p[axis.external]) / d);
      }
      return std::max(0., radius);
   }

   std::optional<Spot> Along(const Spot &at, const Vector &direction, double step)
   {
      Vector proposal = at.coordinates;
      for (unsigned i = 0; i < proposal.size(); ++i)
         proposal[i] = std::fma(step, direction[i], proposal[i]);
      Clamp(proposal);
      if (proposal == at.coordinates)
         return std::nullopt;
      return Evaluate(std::move(proposal));
   }

   struct Line {
      bool usable;
      bool clipped;
      double predictedLoss;
      Spot spot;
   };

   Line CorrectLine(const Spot &current, const Vector &direction, double radius)
   {
      const double negative = Extent(current.coordinates, direction, -1., radius);
      const double positive = Extent(current.coordinates, direction, 1., radius);
      const bool clipped = negative < 0.9 * radius || positive < 0.9 * radius;
      double t1 = -negative;
      double t2 = positive;
      if (negative < 0.15 * positive)
         t1 = 0.5 * positive;
      if (positive < 0.15 * negative)
         t2 = -0.5 * negative;
      if (std::abs(t2 - t1) < 1.e-8)
         return {false, true, infinity, current};

      const auto first = Along(current, direction, t1);
      const auto second = Along(current, direction, t2);
      if (!first || !second)
         return {false, clipped, infinity, current};

      const double y1 = first->value - current.value;
      const double y2 = second->value - current.value;
      const double curvature = (y2 / t2 - y1 / t1) / (t2 - t1);
      const double derivative = std::fma(-curvature, t1, y1 / t1);
      const double noise = Noise(current.value);
      Spot best = current;
      const double improvementFloor = (scaledStop ? 0.5 : 1.) * noise;
      if (first->value < best.value - improvementFloor)
         best = *first;
      if (second->value < best.value - improvementFloor)
         best = *second;
      const double inner = std::min(std::abs(t1), std::abs(t2));
      if (!std::isfinite(curvature) || !std::isfinite(derivative))
         return {false, clipped, infinity, best};
      if (!(curvature * inner * inner > noise)) {
         const bool projectedMinimum = (negative == 0. && y1 > 2. * noise && y2 > y1 + 2. * noise) ||
                                       (positive == 0. && y2 > 2. * noise && y1 > y2 + 2. * noise);
         return {projectedMinimum, clipped, projectedMinimum ? 0. : infinity, best};
      }

      const double move = std::clamp(-derivative / (2. * curvature), -negative, positive);
      const double predictedLoss = -move * (derivative + curvature * move);
      if (predictedLoss > noise && std::abs(move - t1) > 0.03 * radius && std::abs(move - t2) > 0.03 * radius) {
         auto predicted = Along(current, direction, move);
         if (predicted && predicted->value < best.value - improvementFloor)
            best = std::move(*predicted);
      }
      return {true, clipped, predictedLoss, best};
   }

   std::optional<Spot> Correct(Spot start, const Matrix &basis, bool verifyParent = false)
   {
      const double noise = Noise(start.value);
      double radius = std::clamp(4. * std::sqrt(noise / up), 0.085, 0.25);
      bool shrunk = false;
      for (unsigned sweep = 0; sweep < (verifyParent ? 2u : 6u); ++sweep) {
         const double before = start.value;
         double loss = 0.;
         unsigned uncertain = 0;
         bool nearBound = false;
         for (const auto &direction : basis) {
            auto line = CorrectLine(start, direction, radius);
            if (!line.usable)
               ++uncertain;
            else
               loss += line.predictedLoss;
            nearBound |= line.clipped;
            start = std::move(line.spot);
         }
         if (!verifyParent && nearBound && basis.size() > 1) {
            // At a face the rotated covariance directions need not span its tangent cone.
            loss = 0.;
            uncertain = 0;
            for (const auto &direction : coordinateDirections) {
               auto line = CorrectLine(start, direction, radius);
               if (line.usable)
                  loss += line.predictedLoss;
               else
                  ++uncertain;
               start = std::move(line.spot);
            }
         }
         const double improvement = before - start.value;
         const double noiseFactor = scaledStop && !verifyParent ? 2. * basis.size() : 2.;
         const double quiet = std::max(noiseFactor * noise, 0.0015 * up);
         if (logging)
            std::fprintf(stderr, "sweep %u radius %.5f change/Up %.6g model/Up %.6g uncertain %u bound %d\n",
                         sweep, radius, improvement / up, loss / up, uncertain, nearBound);
         if (!uncertain && improvement <= quiet && loss <= quiet) {
            start.uncertainty = std::max(quiet, loss);
            return start;
         }
         if (calls >= limit)
            break;
         if (uncertain || improvement > 0.02 * up) {
            radius = std::min(0.45, 1.6 * radius);
         } else if (scaledStop && improvement == 0.) {
            if (shrunk)
               return std::nullopt;
            radius *= 0.75;
            shrunk = true;
         }
      }
      return std::nullopt;
   }

   std::optional<std::pair<double, double>> ConvexBounds(const Spot &at)
   {
      const auto &axis = axes[nuisance.front()];
      const auto &direction = directions.front();
      const unsigned i = axis.external;
      const double noise = Noise(at.value);
      const double radius = std::clamp(3. * std::sqrt(noise / up), 0.035, 0.12);
      for (double width : {radius, 2. * radius, 4. * radius}) {
         const double left = Extent(at.coordinates, direction, -1., width);
         const double right = Extent(at.coordinates, direction, 1., width);
         auto l = left > 0. ? Along(at, direction, -left) : std::optional<Spot>(at);
         auto r = right > 0. ? Along(at, direction, right) : std::optional<Spot>(at);
         if (!l || !r)
            return std::nullopt;
         std::optional<Spot> center = at;
         if (left < 0.2 * right || right < 0.2 * left)
            center = Along(at, direction, 0.5 * (right - left));
         if (!center)
            return std::nullopt;
         const double lv = l->value;
         const double cv = center->value;
         const double rv = r->value;
         const double dleft = center->coordinates[i] - l->coordinates[i];
         const double dright = r->coordinates[i] - center->coordinates[i];
         const double eta = std::max({noise, Noise(lv), Noise(cv), Noise(rv)});
         const bool leftCertified = l->coordinates[i] == axis.lower || lv - cv > 2. * eta;
         const bool rightCertified = r->coordinates[i] == axis.upper || rv - cv > 2. * eta;
         if (!(leftCertified && rightCertified && dleft > 0. && dright > 0.))
            continue;

         const double lowerLeft = cv - eta - std::max(0., rv - cv + 2. * eta) * (dleft / dright);
         const double lowerRight = cv - eta - std::max(0., lv - cv + 2. * eta) * (dright / dleft);
         const double upper = std::min({at.value, lv, cv, rv}) + eta;
         return std::pair{std::min(lowerLeft, lowerRight), upper};
      }
      return std::nullopt;
   }

   struct Certificate {
      double lower;
      double upper;
      Spot spot;
   };

   std::optional<Vector> Gradient(const Spot &point)
   {
      Vector gradient = function.Gradient(point.coordinates);
      ++gradientCalls;
      const bool valid = gradient.size() == point.coordinates.size() &&
                         std::all_of(gradient.begin(), gradient.end(), [](double x) { return std::isfinite(x); });
      if (!valid)
         return std::nullopt;
      return gradient;
   }

   Certificate RidgeBounds(const Spot &at, const Vector &gradient, bool all) const
   {
      // If the cost Hessian is bounded below by ridge * I and each gradient
      // component error by gradientError, complete the square on each side
      // of zero. The box constraints apply to these displacement intervals.
      const double eta = Noise(at.value);
      double lower = at.value - eta;
      for (const auto &axis : axes) {
         const unsigned i = axis.external;
         if (!all && i == profiled)
            continue;
         const double g = gradient[i];
         const double dm = std::clamp(-(g + gradientError) / ridge, axis.lower - at.coordinates[i], 0.);
         const double dp = std::clamp(-(g - gradientError) / ridge, 0., axis.upper - at.coordinates[i]);
         const double left = (g + gradientError + 0.5 * ridge * dm) * dm;
         const double right = (g - gradientError + 0.5 * ridge * dp) * dp;
         lower += std::min(left, right);
      }
      return {lower, at.value + eta, at};
   }

   Vector ProjectedStep(const Spot &at, const Vector &gradient, const Matrix &basis) const
   {
      const auto n = gradient.size();
      Matrix inv(n, Vector(n));
      for (const auto &column : basis)
         for (unsigned i = 0; i < n; ++i)
            for (unsigned j = 0; j < n; ++j)
               inv[i][j] = std::fma(column[i], column[j], inv[i][j]);
      for (const auto &axis : axes) {
         const unsigned i = axis.external;
         const bool active = (at.coordinates[i] == axis.lower && gradient[i] > 0.) ||
                             (at.coordinates[i] == axis.upper && gradient[i] < 0.);
         if (!active || !(inv[i][i] > 0.))
            continue;
         // Restrict the covariance preconditioner to the tangent face with
         // a Schur complement. Merely masking the gradient is insufficient
         // because the off-diagonal entries can move an active coordinate.
         const Vector row = inv[i];
         for (unsigned j = 0; j < n; ++j)
            for (unsigned k = 0; k < n; ++k)
               inv[j][k] -= row[j] * (row[k] / row[i]);
         for (unsigned j = 0; j < n; ++j) {
            inv[j][i] = 0.;
            inv[i][j] = 0.;
         }
      }
      Vector direction(n);
      for (unsigned i = 0; i < n; ++i)
         direction[i] = -Dot(gradient, inv[i]) / (2. * up);
      return direction;
   }

   std::optional<Certificate> CorrectWithRidge(Spot start, const Matrix &basis, bool all)
   {
      for (unsigned iteration = 0; iteration < 8; ++iteration) {
         const auto gradient = Gradient(start);
         if (!gradient)
            return std::nullopt;
         auto certificate = RidgeBounds(start, *gradient, all);
         const double noise = Noise(start.value);
         const double allowance = std::max(4. * noise, (all ? 0.005 : 0.009) * up);
         if (certificate.upper - certificate.lower <= allowance)
            return certificate;

         const Vector direction = ProjectedStep(start, *gradient, basis);
         std::optional<Spot> improved;
         for (double alpha : {1., 0.5, 0.25, 0.125, 0.0625}) {
            Vector candidate = start.coordinates;
            for (unsigned i = 0; i < direction.size(); ++i)
               candidate[i] = std::fma(alpha, direction[i], start.coordinates[i]);
            Clamp(candidate);
            Vector displacement(candidate.size());
            for (unsigned i = 0; i < candidate.size(); ++i)
               displacement[i] = candidate[i] - start.coordinates[i];
            const double linear = Dot(displacement, *gradient);
            if (!(linear < 0.))
               continue;
            auto trial = Evaluate(std::move(candidate));
            if (!trial)
               continue;
            if (trial->value <= start.value + 0.05 * linear + 2. * noise) {
               improved = std::move(trial);
               break;
            }
         }
         if (!improved)
            return std::nullopt;
         start = std::move(*improved);
      }
      return std::nullopt;
   }

   std::optional<ProfilePoint> Profile(double t)
   {
      Vector x = root;
      const ProfilePoint *closest = nullptr;
      const ProfilePoint *second = nullptr;
      for (const auto &p : points) {
         if (!closest || std::abs(p.t - t) < std::abs(closest->t - t)) {
            second = closest;
            closest = &p;
         } else if (!second || std::abs(p.t - t) < std::abs(second->t - t)) {
            second = &p;
         }
      }
      for (unsigned j = 0; j < nuisance.size(); ++j) {
         const unsigned external = axes[nuisance[j]].external;
         double prediction = slope[j];
         if (second && std::abs(closest->t - second->t) > 0.035 &&
             std::abs(closest->t - t) < 1.6 * std::abs(closest->t - second->t)) {
            prediction = (closest->spot.coordinates[external] - second->spot.coordinates[external]) /
                         (closest->t - second->t);
         }
         x[external] = closest ? closest->spot.coordinates[external] + (t - closest->t) * prediction
                               : root[external] + t * prediction;
      }
      x[profiled] = std::fma(t, signedScale, root[profiled]);
      Clamp(x);
      auto start = Evaluate(std::move(x));
      if (!start)
         return std::nullopt;
      if (ridge > 0.) {
         auto bound = CorrectWithRidge(std::move(*start), directions, false);
         if (!bound)
            return std::nullopt;
         if (logging)
            std::fprintf(stderr, "profile t=%.9g level/Up=%.8g bracket=(%.8g, %.8g) calls=%u gradients=%u\n",
                         t, (bound->spot.value - parent.Fval()) / up, (bound->lower - parent.Fval()) / up,
                         (bound->upper - parent.Fval()) / up, calls, gradientCalls);
         return ProfilePoint{t, std::move(bound->spot), bound->lower, bound->upper};
      }
      auto corrected = Correct(std::move(*start), directions);
      if (!corrected)
         return std::nullopt;
      const double eta = Noise(corrected->value);
      double lower = corrected->value - corrected->uncertainty - eta;
      double upper = corrected->value + eta;
      if (convex) {
         auto certificate = ConvexBounds(*corrected);
         if (!certificate)
            return std::nullopt;
         lower = certificate->first;
         upper = certificate->second;
      }
      if (logging)
         std::fprintf(stderr, "profile t=%.9g level/Up=%.8g bracket=(%.8g, %.8g) calls=%u\n",
                      t, (corrected->value - parent.Fval()) / up, (lower - parent.Fval()) / up,
                      (upper - parent.Fval()) / up, calls);
      return ProfilePoint{t, std::move(*corrected), lower, upper};
   }

   std::optional<ProfilePoint> Walk()
   {
      failure = "parent evaluation";
      const auto parentSample = Evaluate(root);
      if (!parentSample)
         return std::nullopt;
      const double eta = Noise(parentSample->value);
      if (std::abs(parentSample->value - parent.Fval()) > 2. * eta)
         return std::nullopt;
      failure = "parent verification";
      double targetLow = target;
      double targetHigh = target;
      if (ridge > 0.) {
         auto bounds = CorrectWithRidge(*parentSample, allDirections, true);
         if (!bounds || parentSample->value - bounds->spot.value > std::max(0.003 * up, 4. * eta))
            return std::nullopt;
         targetLow = bounds->lower + up;
         targetHigh = bounds->upper + up;
      } else {
         auto verified = Correct(*parentSample, allDirections, true);
         if (!verified || parentSample->value - verified->value > std::max(0.003 * up, 4. * eta))
            return std::nullopt;
         if (includeParentUncertainty) {
            targetLow = verified->value - eta - verified->uncertainty + up;
            targetHigh = verified->value + eta + up;
         }
      }
      points.push_back({0., *parentSample, -infinity, parentSample->value + eta});
      double t = std::min(0.5, 0.8 * tmax);
      for (unsigned iteration = 0; iteration < 15; ++iteration) {
         failure = "profile corrector";
         auto p = Profile(t);
         if (!p)
            return std::nullopt;
         failure = "new minimum";
         if (p->upper < parent.Fval() - std::max(0.004 * up, 4. * eta))
            return std::nullopt;
         points.push_back(std::move(*p));
         const ProfilePoint *inside = &points.front();
         const ProfilePoint *outside = nullptr;
         const ProfilePoint *best = &points.back();
         for (const auto &point : points) {
            if (point.upper < targetLow && point.t > inside->t)
               inside = &point;
            if (point.lower > targetHigh && (!outside || point.t < outside->t))
               outside = &point;
            if (std::abs(point.spot.value - target) < std::abs(best->spot.value - target))
               best = &point;
         }

         failure = "inconsistent bracket";
         if (outside && outside->t < inside->t)
            return std::nullopt;

         if (useConvexLevel && best->t > 0.) {
            const double parentUpper = points.front().upper;
            const double rise = targetLow - parentUpper;
            const double residual = std::max(targetHigh - best->lower, best->upper - targetLow);
            // Convexity compares the chord through the anchor and trial
            // against the same chord through the exact crossing. A positive
            // chord slope also proves the crossing exists if the ray is
            // unrestricted; otherwise extrapolate to the physical limit.
            const double slope = (best->lower - parentUpper) / best->t;
            const bool crossingExists = slope > 0. &&
               (!physicalLimit || best->lower + (tmax - best->t) * slope > targetHigh);
            if (rise > 0. && crossingExists && residual <= 0.012 * rise)
               return *best;
         }

         const double width = 0.024 * (convex || ridge > 0. ? best->t : std::max(0.5, best->t));
         if (outside && outside->t - inside->t <= width && best->t > 0. &&
             best->t >= inside->t && best->t <= outside->t &&
             std::abs(best->spot.value - target) < std::max(0.005 * up, 3. * eta))
            return *best;
         if (t == tmax && !outside && points.back().upper < targetLow && physicalLimit) {
            points.back().atLimit = true;
            return points.back();
         }

         // Interpolate in sqrt(profile rise), which is linear on a quadratic profile.
         auto ordinate = [&](const ProfilePoint &p) {
            return std::sqrt(std::max(0., (p.spot.value - parent.Fval()) / up));
         };
         double guess = infinity;
         if (outside) {
            const double a = ordinate(*inside);
            const double b = ordinate(*outside);
            guess = inside->t + (outside->t - inside->t) * (1. - a) / (b - a);
            const double span = outside->t - inside->t;
            guess = std::clamp(guess, inside->t + 0.1 * span, outside->t - 0.1 * span);
         } else if (ordinate(*best) > 0.05) {
            guess = best->t / ordinate(*best);
            if (!(guess > inside->t + 0.08 && guess < 2.3 * t))
               guess = 1.65 * inside->t;
         } else {
            guess = std::max(1., 1.65 * t);
         }

         // Query the two flanks of an already observed near-level value directly.
         if (best->t > 0. && std::abs(best->spot.value - target) < 0.012 * up) {
            const double flank = 0.48 * width;
            if (inside->t < best->t - flank)
               guess = best->t - flank;
            else if (!outside || outside->t > best->t + flank)
               guess = best->t + flank;
         }
         guess = std::min(guess, tmax);
         const auto seen = [&](double proposed) {
            return std::any_of(points.begin(), points.end(), [&](const auto &p) {
               return std::abs(p.t - proposed) < 1.e-6 * std::max(1., std::abs(proposed));
            });
         };
         if (seen(guess) && outside)
            guess = 0.5 * (inside->t + outside->t);
         failure = "repeat trial coordinate";
         if (!(guess > 0.) || seen(guess))
            return std::nullopt;
         t = guess;
      }
      failure = "iteration limit";
      return std::nullopt;
   }
};

std::optional<MnCross> Recover(const FCNBase &function, const FunctionMinimum &minimum,
                              const MnCross &failed, unsigned profiled, int sign, double step,
                              unsigned maxCalls)
{
   const auto &parent = minimum.UserState();
   const double epsilon = parent.Precision().Eps();
   const double up = function.Up();
   const double noise = epsilon * (std::abs(parent.Fval()) + up);
   if (failed.IsValid() || failed.NewMinimum() || failed.AtMaxFcn() ||
       !std::isfinite(epsilon) || epsilon < 1.e-8 || !(up > 0.) ||
       !std::isfinite(noise) || noise > 0.003 * up || !std::isfinite(step) || step * sign <= 0. ||
       parent.VariableParameters() < 2 || parent.VariableParameters() > 7 ||
       parent.CovarianceStatus() != 3 || failed.NFcn() >= maxCalls)
      return std::nullopt;

   const char *selected = std::getenv("MINUIT_CONTINUATION_MODE");
   const std::string_view mode = selected ? selected : "";
   const bool convex = mode == "convex" || mode == "convex-level";
   const bool ridgeRequested = mode == "ridge" || mode == "ridge-level";
   const bool useConvexLevel = mode == "convex-level" || mode == "ridge-level";
   if (mode != "local" && mode != "guard-parent" && mode != "scaled-stop" && !convex && !ridgeRequested)
      return std::nullopt;
   const auto &parameter = parent.Parameter(profiled);
   double physicalT = infinity;
   if (sign > 0 && parameter.HasUpperLimit())
      physicalT = (parameter.UpperLimit() - parent.Value(profiled)) / step;
   if (sign < 0 && parameter.HasLowerLimit())
      physicalT = (parameter.LowerLimit() - parent.Value(profiled)) / step;
   const double tmax = std::min(4., physicalT);
   double ridge = 0.;
   double gradientError = 0.;
   if (ridgeRequested) {
      const char *hessianLower = std::getenv("MINUIT_CONTINUATION_RIDGE");
      const char *gradientBound = std::getenv("MINUIT_CONTINUATION_GRAD_ERROR");
      ridge = hessianLower ? std::strtod(hessianLower, nullptr) : 0.;
      gradientError = gradientBound ? std::strtod(gradientBound, nullptr) : -1.;
      if (!function.HasGradient() || function.gradParameterSpace() != GradientParameterSpace::External ||
          !(ridge > 0.) || !std::isfinite(ridge) || !(gradientError >= 0.) || !std::isfinite(gradientError))
         return std::nullopt;
   }
   const unsigned maxExtra = 48u + 34u * parent.VariableParameters();
   Search search{function, parent, up, epsilon, parent.Fval() + up, tmax, step, profiled,
                 std::min(maxCalls - failed.NFcn(), maxExtra), convex, physicalT == tmax,
                 mode == "guard-parent" || mode == "scaled-stop", mode == "scaled-stop", useConvexLevel, ridge, gradientError,
                 std::getenv("MINUIT_CONTINUATION_LOG") != nullptr};
   if (!(tmax > 0.) || !search.SetUp())
      return std::nullopt;
   const auto endpoint = search.Walk();
   if (search.logging)
      std::fprintf(stderr, "recover %u side=%d success=%d extra calls=%u gradients=%u nonfinite=%u %s\n",
                   profiled, sign, bool(endpoint), search.calls, search.gradientCalls, search.nonfinite,
                   endpoint ? "" : search.failure);
   unsigned nfcn = failed.NFcn() + search.calls;
   if (!endpoint) {
      if (nfcn >= maxCalls)
         return MnCross(failed.State(), nfcn, MnCross::CrossFcnLimit{});
      return MnCross(failed.State(), nfcn);
   }
   auto state = parent;
   for (const auto &axis : search.axes)
      state.SetValue(axis.external, endpoint->spot.coordinates[axis.external]);
   state.Fix(profiled);
   // Numerical experiment only. A production state would store the measured
   // endpoint cost and quality separately from the parent's covariance.
   if (endpoint->atLimit)
      return MnCross(state, nfcn, MnCross::CrossParLimit{});
   return MnCross(endpoint->t - 1., state, nfcn);
}
}

#endif
