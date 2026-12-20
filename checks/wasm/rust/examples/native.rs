// SPDX-License-Identifier: LGPL-2.1-or-later
use minuit_checks::{bounded, fit, round_trip};

fn main() {
    for (x, upper, target) in [(1.5, 1e9, 1.5), (0., 10., 2.), (0., 10., -2.)] {
        println!(
            "bounded {x} {upper} {target} {:?}",
            bounded(x, upper, target)
        );
    }
    for method in 0..4 {
        for (x, y, sx, sy) in [(-2.7, 1.6, 0.1, 0.1), (0.8, -1.1, 0.2, 0.07)] {
            let result = fit(method, x, y, sx, sy);
            println!("{method} {x} {y} {sx} {sy} {result:?}");
        }
    }
    for (x, a, b) in [(1.5, 0., 1e9), (1.5, 0., 1e12), (1.5, -2., 3.)] {
        println!("roundTrip {x} {a} {b} {:?}", round_trip(x, a, b));
    }
}
