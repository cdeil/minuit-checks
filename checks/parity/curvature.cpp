#include "Minuit2/AnalyticalGradientCalculator.h"
#include "Minuit2/FCNBase.h"
#include "Minuit2/MinimumParameters.h"
#include "Minuit2/MnUserTransformation.h"

#include <cmath>
#include <iostream>
#include <vector>

using namespace ROOT::Minuit2;
using Values = std::vector<double>;

struct Quadratic final : FCNBase {
    double Up() const override { return 1.; }
    double operator()(const Values &p) const override { return (p[0] - 3.) * (p[0] - 3.); }
    bool HasGradient() const override { return true; }
    Values Gradient(const Values &p) const override { return {2. * (p[0] - 3.)}; }
    bool HasG2() const override { return true; }
    Values G2(const Values &) const override { return {2.}; }
    bool HasHessian() const override { return true; }
    Values Hessian(const Values &) const override { return {2.}; }
};

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    const double expected = std::stod(argv[1]);
    Quadratic f;
    MnUserTransformation t;
    t.Add("x", 0.5, 0.1, -1., 1.);
    MnAlgebraicVector angle(1), g2(1);
    angle(0) = t.Ext2int(0, 0.5);
    MinimumParameters p(angle, f({0.5}));
    AnalyticalGradientCalculator calc(f, t);
    MnAlgebraicSymMatrix h(1);
    if (!calc.G2(p, g2) || !calc.Hessian(p, h)) return 1;
    std::cout << "C++ G2 = " << g2(0) << ", Hessian = " << h(0, 0) << '\n';
    return !(std::abs(g2(0) - expected) < 1e-12 && std::abs(h(0, 0) - expected) < 1e-12);
}
