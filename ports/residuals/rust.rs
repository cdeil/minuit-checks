use minuit2::{MnLeastSquares, MnMinos, Residuals, SumOfSquares};
use std::ffi::c_int;
use std::slice;

type Evaluate = extern "C" fn(*const f64, *mut f64);

#[repr(C)]
pub struct Fit {
    x: *mut f64,
    errors: *mut f64,
    fval: f64,
    nfcn: usize,
    valid: c_int,
    call_limit: c_int,
    unproven: c_int,
    covariance: c_int,
}

#[repr(C)]
pub struct Profile {
    parameter: usize,
    up: f64,
    residual: Evaluate,
    lower: f64,
    upper: f64,
    lower_valid: c_int,
    upper_valid: c_int,
    nfcn: usize,
}

struct Model {
    nobs: usize,
    evaluate: Evaluate,
    up: f64,
}

impl Residuals for Model {
    fn residuals(&self, p: &[f64]) -> Vec<f64> {
        let mut r = vec![0.0; self.nobs];
        (self.evaluate)(p.as_ptr(), r.as_mut_ptr());
        r
    }

    fn error_def(&self) -> f64 {
        self.up
    }
}

/// # Safety
/// The caller owns arrays of length n and an initialized Fit with two writable arrays of length n.
/// The callback takes n coordinates and writes m residuals. Pointers remain valid for the call.
/// If supplied, the profile uses the same dimensions and an in-range parameter index.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn run_rust(
    n: usize,
    m: usize,
    start: *const f64,
    step: *const f64,
    limit: usize,
    tolerance: f64,
    residual: Evaluate,
    out: &mut Fit,
    profile: Option<&mut Profile>,
) -> c_int {
    let (start, step) = unsafe {
        (
            slice::from_raw_parts(start, n),
            slice::from_raw_parts(step, n),
        )
    };
    let residuals = Model {
        nobs: m,
        evaluate: residual,
        up: 1.0,
    };
    let mut solver = MnLeastSquares::new().max_fcn(limit).tolerance(tolerance);
    for (i, (&x, &s)) in start.iter().zip(step).enumerate() {
        solver = solver.add(format!("p{i}"), x, s);
    }
    let Ok(mut result) = solver.minimize(&residuals) else {
        return 1;
    };
    let state = result.user_state();
    unsafe {
        slice::from_raw_parts_mut(out.x, n).copy_from_slice(&result.params());
        slice::from_raw_parts_mut(out.errors, n).copy_from_slice(&state.errors());
    }
    out.fval = result.fval();
    out.nfcn = result.nfcn();
    out.valid = result.is_valid().into();
    out.call_limit = result.reached_call_limit().into();
    out.unproven = result.is_unproven().into();
    out.covariance = state.covariance_status();
    if let Some(profile) = profile.filter(|_| result.is_valid()) {
        result.set_error_def(profile.up);
        let model = Model {
            nobs: m,
            evaluate: profile.residual,
            up: profile.up,
        };
        let errors = MnMinos::new(&SumOfSquares(&model), &result)
            .with_max_calls(limit)
            .minos(profile.parameter);
        profile.lower = errors.lower_error();
        profile.upper = errors.upper_error();
        profile.lower_valid = errors.lower_valid().into();
        profile.upper_valid = errors.upper_valid().into();
        profile.nfcn = errors.nfcn();
    }
    0
}
