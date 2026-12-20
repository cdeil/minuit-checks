//! Exercise the same analytic profiles as patches/root/minos/units.py.
use minuit2::{MnMigrad, MnMinos};
use std::cell::Cell;

fn fit(unit: f64, left: f64, right: f64, skew: f64, slope: f64) {
    let calls = Cell::new(0);
    let outside = Cell::new(0);
    let cost = |p: &[f64]| {
        calls.set(calls.get() + 1);
        if !(-left * unit..=right * unit).contains(&p[0]) {
            outside.set(outside.get() + 1);
        }
        let z = p[0] / unit;
        let residual = if skew == 0. {
            z
        } else {
            (skew * z).exp_m1() / skew
        };
        residual.powi(2) + (p[1] - slope * z).powi(2)
    };
    let inv = |t: f64| {
        if skew == 0. {
            t
        } else {
            (skew * t).ln_1p() / skew
        }
    };
    let lo = (-left).max(inv(-1.));
    let hi = right.min(inv(1.));
    let m = MnMigrad::new()
        .add_limited("x", 0., unit, -left * unit, right * unit)
        .add("y", 0., 1.)
        .minimize(&cost);
    assert!(m.is_valid() && m.fval() < 1e-8);
    calls.set(0);
    outside.set(0);
    let e = MnMinos::new(&cost, &m).minos(0);
    let lower = (e.min() + e.lower_error()) / unit;
    let upper = (e.min() + e.upper_error()) / unit;
    let ok = (lower - lo).abs() < 0.01 && (upper - hi).abs() < 0.01;
    println!(
        "{unit:e} {left} {right} {skew} {slope} {lo} {hi} {lower} {upper} {} {} {} {} {} {} {}",
        calls.get(),
        e.nfcn(),
        outside.get(),
        u8::from(e.is_valid()),
        u8::from(e.is_valid() && ok),
        u8::from(e.at_lower_limit()),
        u8::from(e.at_upper_limit())
    );
}

fn main() {
    println!(
        "unit left right skew slope lo hi lower upper calls reported outside valid pass at_lower at_upper"
    );
    let bounds = [0.25, 0.75, 1.01, 1.25, 2., 10.];
    for unit in [1., 1e-12, 1e-15, 1e-16, 1e-18, 1e-24] {
        for left in bounds {
            for right in bounds {
                for skew in [-0.5, 0., 0.5] {
                    for slope in [0., 1.5] {
                        fit(unit, left, right, skew, slope);
                    }
                }
            }
        }
    }
}
