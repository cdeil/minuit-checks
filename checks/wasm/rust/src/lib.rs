// SPDX-License-Identifier: LGPL-2.1-or-later
use minuit2::transform::{ParameterTransform, SinTransform};
use minuit2::{FCN, FCNGradient, MnHesse, MnMachinePrecision, MnMigrad, MnMinos, MnSimplex};
use std::cell::{Cell, RefCell};

struct Quadratic {
    target: f64,
    first: Cell<f64>,
    calls: Cell<usize>,
}

impl FCN for Quadratic {
    fn value(&self, p: &[f64]) -> f64 {
        if self.calls.get() == 0 {
            self.first.set(p[0]);
        }
        self.calls.set(self.calls.get() + 1);
        (p[0] - self.target).powi(2)
    }
}

impl FCNGradient for Quadratic {
    fn gradient(&self, p: &[f64]) -> Vec<f64> {
        vec![2.0 * (p[0] - self.target)]
    }
}

pub fn bounded(start: f64, upper: f64, target: f64) -> Vec<f64> {
    let f = Quadratic {
        target,
        first: Cell::new(f64::NAN),
        calls: Cell::new(0),
    };
    let m = MnMigrad::new()
        .add_limited("x", start, 0.1, 0., upper)
        .minimize_grad(&f);
    vec![
        f.first.get(),
        m.params()[0],
        m.fval(),
        f.calls.get() as f64,
        f64::from(m.is_valid()),
    ]
}

#[unsafe(no_mangle)]
pub extern "C" fn round_trip(x: f64, a: f64, b: f64) -> f64 {
    let angle = SinTransform.ext2int(x, b, a, &MnMachinePrecision::new());
    SinTransform.int2ext(angle, b, a)
}

// Fixed header: valid, x, y, F, ex, ey, cov(xx, xy, yy), MINOS(x-, x+, y-, y+).
// Missing fields use NaN. The rest of the buffer holds (x, y, F) triples.
pub fn fit(method: u32, x: f64, y: f64, sx: f64, sy: f64) -> Vec<f64> {
    let calls = RefCell::new(Vec::new());
    let objective = |p: &[f64]| {
        let (x, y) = (p[0], p[1]);
        let residual = (y - 0.45 * x - 0.18 * x * x) / 0.55;
        let f = x * x + residual * residual;
        calls.borrow_mut().extend([x, y, f]);
        f
    };

    let mut minimum = if method == 1 {
        MnSimplex::new()
            .add("x", x, sx)
            .add("y", y, sy)
            .minimize(&objective)
    } else {
        MnMigrad::new()
            .add("x", x, sx)
            .add("y", y, sy)
            .minimize(&objective)
    };
    if method == 2 || method == 3 {
        calls.borrow_mut().clear();
    }
    if method == 2 {
        minimum = MnHesse::new().calculate(&objective, &minimum);
    }

    let mut valid = minimum.is_valid();
    let mut out = vec![f64::NAN; 13];
    out[1..3].copy_from_slice(&minimum.params());
    out[3] = minimum.fval();
    out[4..6].copy_from_slice(&minimum.user_state().errors());
    if let Some(cov) = minimum.user_state().covariance() {
        out[6..9].copy_from_slice(&[cov.get(0, 0), cov.get(0, 1), cov.get(1, 1)]);
    }
    if method == 3 && valid {
        let minos = MnMinos::new(&objective, &minimum);
        for axis in 0..2 {
            let error = minos.minos_error(axis);
            valid &= error.is_valid();
            let start = 9 + 2 * axis;
            out[start..start + 2].copy_from_slice(&[error.lower_error(), error.upper_error()]);
        }
    }
    out[0] = f64::from(valid);
    out.extend(calls.into_inner());
    out
}

#[cfg(target_arch = "wasm32")]
mod wasm {
    use super::*;
    // The browser copies the result synchronously before the next call.
    thread_local! {
        static RESULT: RefCell<Vec<f64>> = const { RefCell::new(Vec::new()) };
    }

    #[unsafe(no_mangle)]
    pub extern "C" fn run(method: u32, x: f64, y: f64, sx: f64, sy: f64) -> *const f64 {
        store(fit(method, x, y, sx, sy))
    }

    #[unsafe(no_mangle)]
    pub extern "C" fn minimize(start: f64, upper: f64, target: f64) -> *const f64 {
        store(bounded(start, upper, target))
    }

    fn store(result: Vec<f64>) -> *const f64 {
        let ptr = result.as_ptr();
        RESULT.set(result);
        ptr
    }

    #[unsafe(no_mangle)]
    pub extern "C" fn result_len() -> usize {
        RESULT.with_borrow(Vec::len)
    }
}
