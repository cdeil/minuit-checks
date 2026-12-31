   bool Enabled(char probe) const
   {
      const char *selected = std::getenv("BASIN_PROBES");
      return selected && std::string_view(selected).find(probe) != std::string_view::npos;
   }

   Matrix CorrelatedAxes() const
   {
      Matrix result;
      for (unsigned j : nuisance) {
         const unsigned external = axes[j].external;
         Vector row(root.size());
         for (const auto &column : directions)
            for (unsigned i = 0; i < root.size(); ++i)
               row[i] += column[external] * column[i];
         const double scale = std::sqrt(row[external]);
         for (double &v : row)
            v /= scale;
         bool redundant = std::any_of(result.begin(), result.end(), [&](const Vector &prior) {
            return std::abs(prior[external]) > 0.97 * scale;
         });
         if (!redundant)
            result.push_back(std::move(row));
      }
      return result;
   }

   std::optional<Spot> Challenger(const ProfilePoint &end, bool early = false)
   {
      const double improvement = std::max(0.02 * up, 8. * Noise(end.spot.value));
      auto check = [&](std::optional<Spot> test, const char *kind) -> std::optional<Spot> {
         if (!test || test->value >= end.spot.value - improvement)
            return std::nullopt;
         if (std::getenv("BASIN_TRACE"))
            std::fprintf(stderr, "challenge %s %.9g %.9g\n", kind, end.t, (end.spot.value - test->value) / up);
         return test;
      };
      auto evaluate = [&](Vector at, const char *kind) {
         at[profiled] = end.spot.coordinates[profiled];
         Clamp(at);
         if (at == end.spot.coordinates)
            return std::optional<Spot>{};
         return check(Evaluate(std::move(at)), kind);
      };

      if ((!early && Enabled('W')) || (early && Enabled('P'))) {
         std::vector<const ConditionalWitness *> candidates;
         for (const auto &trial : witnesses) {
            if (trial.coordinates.size() != root.size() || !std::isfinite(trial.value))
               continue;
            const double t = (trial.coordinates[profiled] - root[profiled]) / signedScale;
            if (!(t > 0.25 && std::abs(end.t - t) < end.t))
               continue;
            candidates.push_back(&trial);
         }
         const auto distance = [&](auto trial) {
            return std::abs(end.spot.coordinates[profiled] - trial->coordinates[profiled]);
         };
         std::stable_sort(candidates.begin(), candidates.end(),
                          [&](auto a, auto b) { return distance(a) < distance(b); });
         Vector previous;
         unsigned attempted = 0;
         for (auto trial : candidates) {
            auto coordinates = trial->coordinates;
            coordinates[profiled] = end.spot.coordinates[profiled];
            if (coordinates == previous)
               continue;
            previous = coordinates;
            if (auto better = evaluate(std::move(coordinates), "witness"))
               return better;
            if (++attempted == 2)
               break;
         }
      }

      if (early)
         return std::nullopt;

      if (Enabled('R')) {
         // Test the parent tangent predictor and reflect the endpoint across it.
         for (double reflection : {0., 1., 3.}) {
            Vector at = end.spot.coordinates;
            for (unsigned j = 0; j < nuisance.size(); ++j) {
               unsigned external = axes[nuisance[j]].external;
               const double predicted = std::fma(end.t, slope[j], root[external]);
               at[external] = predicted + reflection * (predicted - at[external]);
            }
            if (auto better = evaluate(std::move(at), "reflection"))
               return better;
         }
      }

      const char *selectedThreshold = std::getenv("BASIN_SOFTEN_THRESHOLD");
      const double threshold = selectedThreshold ? std::strtod(selectedThreshold, nullptr) : 0.8;
      if (Enabled('C') || Enabled('E') || Enabled('A') ||
          (Enabled('G') && end.spot.conditionalCurvature < threshold)) {
         const auto basis = Enabled('C') ? directions : CorrelatedAxes();
         const Vector radii = Enabled('A') ? Vector{0.6, 1.2} : Vector{0.5, 1., 2.};
         for (double radius : radii) {
            for (const auto &direction : basis) {
               for (double sign : {1., -1.}) {
                  const double t = Extent(end.spot.coordinates, direction, sign, radius);
                  if (t <= 0. || (t < radius && t < 0.52 * radius))
                     continue;
                  if (auto better = check(Along(end.spot, direction, sign * t), "wide"))
                     return better;
               }
            }
         }
      }
      return std::nullopt;
   }
