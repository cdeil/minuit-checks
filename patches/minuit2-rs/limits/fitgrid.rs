//! Mirror the ROOT wide-interval grid. Score the cost at the returned point.
use minuit2::{FCN, FCNGradient, MnMigrad};
use std::cell::Cell;

struct Bowl {
    sign: f64,
    target: f64,
    sigma: f64,
    analytic: bool,
    first: Cell<f64>,
}

impl FCN for Bowl {
    fn value(&self, p: &[f64]) -> f64 {
        if self.first.get().is_nan() {
            self.first.set(p[0]);
        }
        let z = (self.sign * p[0] - self.target) / self.sigma;
        let r = if p.len() == 1 { 0.0 } else { p[1] - 2.0 * z };
        z * z + r * r
    }

    fn has_gradient(&self) -> bool {
        self.analytic
    }
}

impl FCNGradient for Bowl {
    fn gradient(&self, p: &[f64]) -> Vec<f64> {
        let z = (self.sign * p[0] - self.target) / self.sigma;
        if p.len() == 1 {
            return vec![2.0 * self.sign * z / self.sigma];
        }
        let r = p[1] - 2.0 * z;
        vec![2.0 * self.sign * (z - 2.0 * r) / self.sigma, 2.0 * r]
    }
}

fn fit(f: &Bowl, dim: usize, width: f64, start: f64) {
    let edge = width * f.sign;
    let mut m = MnMigrad::new().max_fcn(1000).add_limited(
        "x",
        f.sign * start,
        0.1 * f.sigma,
        edge.min(0.),
        edge.max(0.),
    );
    if dim == 2 {
        m = m.add("y", 1., 0.1);
    }
    let minimum = if f.analytic {
        m.minimize_grad(f)
    } else {
        m.minimize(f)
    };
    let p = minimum.params();
    let x = f.sign * p[0];
    let excess = f.value(&p) - (f.target.min(0.) / f.sigma).powi(2);
    let valid = minimum.is_valid();
    let pass = valid && (0.0..=width).contains(&x) && (-1e-8..=0.01).contains(&excess);
    println!(
        "{} {dim} {width} {} {} {} {start} {} {} {x} {excess} {} {}",
        u8::from(f.analytic),
        f.sign,
        f.target,
        f.sigma,
        u8::from(pass),
        u8::from(valid),
        f.first.get() * f.sign,
        minimum.nfcn()
    );
}

fn main() {
    for analytic in [false, true] {
        for dim in [1, 2] {
            for width in [4., 1e6, 1e9, 1e12, 1e14, 1e16] {
                for sign in [1., -1.] {
                    for target in [-1., 0., 0.05, 1.5] {
                        for sigma in [0.1, 1.] {
                            for start in [0., 1e-12, 0.3, 1.5, 3.] {
                                let f = Bowl {
                                    sign,
                                    target,
                                    sigma,
                                    analytic,
                                    first: Cell::new(f64::NAN),
                                };
                                fit(&f, dim, width, start);
                            }
                        }
                    }
                }
            }
        }
    }
}
