//! Fit one bounded normal mean with two choices of likelihood offset.
use minuit2::{FCN, MnMigrad};
use std::io;

struct Gaussian {
    goal: f64,
    sigma: f64,
    offset: f64,
}

impl FCN for Gaussian {
    fn value(&self, p: &[f64]) -> f64 {
        let z = p[0] - self.goal;
        (z * z - self.offset) / (2. * self.sigma * self.sigma)
    }

    fn error_def(&self) -> f64 {
        0.5
    }
}

fn main() {
    for line in io::stdin().lines() {
        let data: Vec<f64> = line
            .unwrap()
            .split_whitespace()
            .map(|x| x.parse().unwrap())
            .collect();
        let [strategy, start, step, goal, sigma, shifted] = data[..] else {
            panic!("six fields expected")
        };
        let f = Gaussian {
            goal,
            sigma,
            offset: shifted * (start - goal).powi(2),
        };
        let m = MnMigrad::new()
            .with_strategy(strategy as u32)
            .add_limited("mu", start, step, -3., 3.)
            .tolerance(0.1)
            .minimize(&f);
        println!(
            "fit {} {} {} {} {}",
            m.params()[0],
            m.user_state().error("mu").unwrap(),
            u8::from(m.is_valid()),
            m.edm(),
            m.nfcn()
        );
    }
}
