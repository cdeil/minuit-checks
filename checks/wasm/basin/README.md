# Basin L-BFGS-B comparison

This example uses [Basin 4.2.0](https://crates.io/crates/basin/4.2.0).
The distributed crate's `.cargo_vcs_info.json` identifies
[09fcaa8](https://github.com/jolars/basin/tree/09fcaa8c9284e71c5baac3c06ed360b06fb685f8/crates/basin)
as its source. The [wrapper](src/lib.rs) supplies the interval [0, upper],
the objective (x − target)² and its derivative 2(x − target). It uses
L-BFGS-B with default tolerances and a budget of 200 iterations.

## What happens at zero

L-BFGS-B works in the bounded coordinates. It follows a
[projected path](https://github.com/jolars/basin/blob/09fcaa8c9284e71c5baac3c06ed360b06fb685f8/crates/basin/src/solver/lbfgs/cauchy.rs#L1-L22)
when choosing a step and can
[stop](https://github.com/jolars/basin/blob/09fcaa8c9284e71c5baac3c06ed360b06fb685f8/crates/basin/src/solver/lbfgs.rs#L678-L705)
when the [projected gradient](https://github.com/jolars/basin/blob/09fcaa8c9284e71c5baac3c06ed360b06fb685f8/crates/basin/src/core/convergence.rs#L378-L409)
is small. In one dimension its magnitude is the distance from x to
clamp(x − gradient, 0, upper). At zero with upper bound 10, a target of
2 gives gradient −4 and projected magnitude 4. Moving right helps.
A target of −2 gives gradient +4 and projected magnitude zero. Every
feasible step increases the objective.

`minimize(start, upper, target)` records the first x passed to the cost
function, then reports the final x, objective, Basin's count of objective
requests and its convergence flag. Gradient requests are separate.
This comparison uses an analytic derivative, so the call counts do not
measure relative speed against numerical differentiation.

## Build and verify

Use Rust 1.100.1, Node 24 or newer and
[wasm-bindgen-cli 0.2.130](https://github.com/wasm-bindgen/wasm-bindgen/releases/tag/0.2.130).
Install the CLI on PATH from that release or with Cargo. From the repository root run

```sh
rustup target add wasm32-unknown-unknown
checks/wasm/basin/build.sh
```

The build produces [basin.wasm](../../../docs/wasm/basin.wasm) and
[basin.js](../../../docs/wasm/basin.js). Edit [interface.js](interface.js)
to change the browser API. The build appends the wasm-bindgen code for
Basin's web-time dependency. [Verification](verify.mjs) compares all five
fields from the browser module to a native Rust run on the five test
inputs, then checks the exact constrained minima. Build products go
under `$MINUIT_CHECKS_DATA/tasks/wasm-basin`, defaulting to
`~/data/minuit-checks/tasks/wasm-basin`.
[Licences and source notices](../../../docs/wasm/licenses/basin/NOTICE.txt).
