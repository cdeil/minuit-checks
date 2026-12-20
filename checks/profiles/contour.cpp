#include <Minuit2/FCNBase.h>
#include <Minuit2/FunctionMinimum.h>
#include <Minuit2/MnContours.h>
#include <Minuit2/MnMigrad.h>
#include <Minuit2/MnUserParameters.h>

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <utility>
#include <vector>

using namespace ROOT::Minuit2;

struct Quadratic : FCNBase {
    double rho;
    mutable std::vector<std::pair<double, double>> trials;

    explicit Quadratic(double correlation) : rho(correlation) {}
    double Up() const override { return 1; }

    double profile(double x, double y) const {
        const double r = y - rho * x;
        return x * x + r * r / (1 - rho * rho);
    }

    double operator()(const std::vector<double> &p) const override {
        trials.emplace_back(p[0], p[1]);
        const double r = p[2] - p[0] + 2 * p[1];
        return profile(p[0], p[1]) + r * r;
    }
};

void check(double rho, unsigned n) {
    Quadratic f(rho);
    MnUserParameters p;
    for (auto name : {"x", "y", "z"})
        p.Add(name, 0, 0.1);
    auto minimum = MnMigrad(f, p)();
    if (!minimum.IsValid() || minimum.Fval() != 0)
        throw std::runtime_error("Expected a valid minimum at zero");

    f.trials.clear();
    auto points = MnContours(f, minimum)(0, 1, n);
    if (points.size() != n)
        throw std::runtime_error("Incomplete contour");

    double worst = 0;
    unsigned outside = 0;
    unsigned untried = 0;
    for (const auto &point : points) {
        const double x = point.first;
        const double y = point.second;
        if (rho == 0)
            std::cout << std::setprecision(17) << n << ' ' << x << ' ' << y << '\n';
        const double error = std::abs(f.profile(x, y) - 1);
        if (!std::isfinite(error))
            throw std::runtime_error("Non-finite point");
        worst = std::max(worst, error);
        if (error > 0.01) {
            ++outside;
            if (std::none_of(f.trials.begin(), f.trials.end(), [&](auto xy) {
                    return std::hypot(x - xy.first, y - xy.second) < 1e-10;
                }))
                ++untried;
        }
    }
    std::cerr << "rho=" << rho << " n=" << n << " outside=" << outside
              << " max_error=" << worst << " outside_untried=" << untried << '\n';
}

int main() {
    check(0.6, 4);
    check(0, 8);
    check(0, 64);
}
