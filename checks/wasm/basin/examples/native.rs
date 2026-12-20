// SPDX-License-Identifier: Apache-2.0
fn main() {
    for (start, upper, target) in [
        (1.5, 1e9, 1.5),
        (0.0, 10.0, 2.0),
        (0.0, 10.0, -2.0),
        (1.5, 1e6, 1.5),
        (1.5, 1e12, 1.5),
    ] {
        let result = basin_checks::minimize(start, upper, target);
        println!("[{start}, {upper}, {target}, {result:?}]");
    }
}
