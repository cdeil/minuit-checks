//! Run native Rust MIGRAD and MINOS on the on/off count cases from checks/scaling/onoff.py.
use minuit2::{MnMigrad, MnMinos};
use std::cell::Cell;
use std::io::{self, BufRead};

fn deviance(n: f64, mu: f64) -> f64 {
    if mu <= 0. {
        return f64::INFINITY;
    }
    let z = (mu - n) / n;
    let log = if z.abs() < 0.5 {
        z.ln_1p()
    } else {
        (mu / n).ln()
    };
    2. * n * (z - log)
}
fn cost(on: f64, x: f64, b: f64) -> f64 {
    deviance(on, 10. * x + b) + deviance(50., 5. * b)
}
fn main() {
    println!("row mode best lo hi x excess minimum valid accurate outside calls");
    for (row, line) in io::stdin().lock().lines().skip(1).enumerate() {
        let line = line.unwrap();
        let fields: Vec<_> = line.split_whitespace().collect();
        let num = |i: usize| fields[i].parse::<f64>().unwrap();
        let (on, upper, unit, start, step, mode, best, lo, hi) = (
            num(0),
            num(1),
            num(2),
            num(3),
            num(4),
            fields[5],
            num(6),
            num(7),
            num(8),
        );
        let scale = match mode {
            "step" => step * unit,
            "power" if start != 0. => 10_f64.powf((start * unit).log10().floor()),
            _ => 1.,
        };
        let factor = unit / scale;
        let signal = 10. * best;
        let v = on + 50. - 6. * signal;
        let b = (v + v.hypot(2. * (300. * signal).sqrt())) / 12.;
        let outside = Cell::new(0);
        let calls = Cell::new(0);
        let f = |p: &[f64]| {
            calls.set(calls.get() + 1);
            if !(0.0..=upper * factor).contains(&p[0]) || p[1] < 0. {
                outside.set(outside.get() + 1);
            }
            cost(on, p[0] / factor, p[1])
        };
        let builder = MnMigrad::new().max_fcn(1000);
        let builder = if upper.is_finite() {
            builder.add_limited("x", start * factor, step * factor, 0., upper * factor)
        } else {
            builder.add_lower_limited("x", start * factor, step * factor, 0.)
        };
        let m = builder.add_lower_limited("b", 10., 1., 0.).minimize(&f);
        let x = m.user_state().parameter(0).value() / factor;
        let excess = cost(on, x, m.user_state().parameter(1).value()) - cost(on, best, b);
        let good = m.is_valid() && (-1e-8..=0.01).contains(&excess);
        calls.set(0);
        outside.set(0);
        let (valid, ok) = if good {
            let e = MnMinos::new(&f, &m).with_max_calls(1000).minos(0);
            let lower = x + e.lower_error() / factor;
            let upper = x + e.upper_error() / factor;
            (
                e.is_valid(),
                e.is_valid()
                    && (lower - lo).abs() < (hi - lo) * 0.01
                    && (upper - hi).abs() < (hi - lo) * 0.01,
            )
        } else {
            (false, false)
        };
        println!(
            "{row} {mode} {best} {lo} {hi} {x} {excess} {} {} {} {} {}",
            u8::from(good),
            u8::from(valid),
            u8::from(ok),
            outside.get(),
            calls.get()
        );
    }
}
