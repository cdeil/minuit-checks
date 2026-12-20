//! Check the second derivative in the internal coordinate at x = 1/2.

use minuit2::gradient::AnalyticalGradientCalculator;
use minuit2::minimum::parameters::MinimumParameters;
use minuit2::{FCN, FCNGradient, MinuitParameter, MnUserTransformation};
use nalgebra::DVector;

struct Quadratic;

impl FCN for Quadratic {
    fn value(&self, p: &[f64]) -> f64 {
        (p[0] - 3.0).powi(2)
    }
    fn has_gradient(&self) -> bool {
        true
    }
    fn has_g2(&self) -> bool {
        true
    }
    fn g2(&self, _: &[f64]) -> Vec<f64> {
        vec![2.0]
    }
}

impl FCNGradient for Quadratic {
    fn gradient(&self, p: &[f64]) -> Vec<f64> {
        vec![2.0 * (p[0] - 3.0)]
    }
}

fn main() {
    let mut t = MnUserTransformation::new(vec![MinuitParameter::new(0, "x", 0.5, 0.1)]);
    t.set_limits(0, -1.0, 1.0);
    let angle = DVector::from_element(1, t.ext2int(0, 0.5));
    let p = MinimumParameters::new(angle, Quadratic.value(&[0.5]));
    let g = AnalyticalGradientCalculator::compute(&Quadratic, &t, &p);
    println!("Rust G2 = {}", g.g2()[0]);
    assert!((g.g2()[0] - 4.0).abs() < 1e-12);
}
