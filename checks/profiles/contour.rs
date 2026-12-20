use minuit2::{MnContours, MnMigrad};

fn check(rho: f64, n: usize) {
    let profile = |x: f64, y: f64| x * x + (y - rho * x).powi(2) / (1.0 - rho * rho);
    let f = |p: &[f64]| profile(p[0], p[1]) + (p[2] - p[0] + 2.0 * p[1]).powi(2);
    let minimum = MnMigrad::new()
        .add("x", 0.0, 0.1)
        .add("y", 0.0, 0.1)
        .add("z", 0.0, 0.1)
        .minimize(&f);
    assert!(minimum.is_valid());
    assert_eq!(minimum.fval(), 0.0);

    let points = MnContours::new(&f, &minimum).points(0, 1, n);
    assert_eq!(points.len(), n, "Incomplete contour");

    let mut worst = 0.0_f64;
    let mut outside = 0;
    for (x, y) in points {
        if rho == 0.0 {
            println!("{n} {x:?} {y:?}");
        }
        let error = (profile(x, y) - 1.0).abs();
        assert!(error.is_finite(), "Non-finite point");
        worst = worst.max(error);
        if error > 0.01 {
            outside += 1;
        }
    }
    eprintln!("rho={rho} n={n} outside={outside} max_error={worst:.6e}");
}

fn main() {
    check(0.6, 4);
    check(0.0, 8);
    check(0.0, 64);
}
