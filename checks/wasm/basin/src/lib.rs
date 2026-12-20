// SPDX-License-Identifier: Apache-2.0
use basin::{BoxBounds, Constrained, ConstraintSet, CostFunction, Executor, Gradient, Lbfgsb};
use std::cell::Cell;
use std::convert::Infallible;

struct Quadratic<'a> {
    target: f64,
    first: &'a Cell<Option<f64>>,
}

impl CostFunction for Quadratic<'_> {
    type Param = Vec<f64>;
    type Output = f64;
    type Error = Infallible;

    fn cost(&self, x: &Self::Param) -> Result<f64, Self::Error> {
        if self.first.get().is_none() {
            self.first.set(Some(x[0]));
        }
        Ok((x[0] - self.target).powi(2))
    }
}

impl Gradient for Quadratic<'_> {
    type Gradient = Vec<f64>;

    fn gradient(&self, x: &Self::Param) -> Result<Vec<f64>, Self::Error> {
        Ok(vec![2.0 * (x[0] - self.target)])
    }
}

pub fn minimize(start: f64, upper: f64, target: f64) -> [f64; 5] {
    let first = Cell::new(None);
    let bounds = BoxBounds::new(Some(vec![0.0]), Some(vec![upper]));
    let problem = Constrained::new(
        Quadratic {
            target,
            first: &first,
        },
        ConstraintSet::new().with_bounds(bounds),
    );
    let result = Executor::from_start(problem, Lbfgsb::new(), vec![start])
        .max_iter(200)
        .run()
        .unwrap();
    [
        first.get().unwrap_or(f64::NAN),
        result.param()[0],
        result
            .current_record()
            .and_then(|r| r.cost)
            .unwrap_or(f64::NAN),
        result.cost_evals() as f64,
        f64::from(result.report.termination.is_converged()),
    ]
}

#[cfg(target_arch = "wasm32")]
#[unsafe(no_mangle)]
pub extern "C" fn run(start: f64, upper: f64, target: f64) -> *const f64 {
    thread_local! {
        static RESULT: Cell<[f64; 5]> = const { Cell::new([0.0; 5]) };
    }
    let result = minimize(start, upper, target);
    RESULT.with(|out| {
        out.set(result);
        out.as_ptr().cast()
    })
}
