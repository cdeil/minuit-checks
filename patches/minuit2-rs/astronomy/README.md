# 51 Peg b at observation times

[Review patch](astronomy.patch) for [minuit2-rs #64](https://github.com/machine-made/minuit2-rs/pull/64) at [815880c](https://github.com/machine-made/minuit2-rs/tree/815880c43a2d68537b2bad3bd9d9b34cdf08c455). The proposal targets the PR branch, including its web app. It leaves the fit, uncertainties and data unchanged.

The [time plot](https://github.com/machine-made/minuit2-rs/blob/815880c43a2d68537b2bad3bd9d9b34cdf08c455/web/src/App.tsx#L37-L61) connects 240 samples across 1,823.85 days. Each segment spans 7.63 days, about 1.8 orbital periods. At the APF observation on day 10135.99968 (BJD − 2450000), the line gives +43.86 m/s while the model gives −48.73 m/s. [Explore the interpolation error](https://christophdeil.com/minuit-checks/issues/#astronomy).

Show one short horizontal tick at each of the 27 [predictions already returned by Rust](https://github.com/machine-made/minuit2-rs/blob/815880c43a2d68537b2bad3bd9d9b34cdf08c455/examples/astro_shared/fit.rs#L311-L327). Each uses its own instrument’s zero point. The time view no longer requests either dense curve. The phase view keeps its continuous orbit. Closely spaced observations can still overlap.

## Reproduce

From the minuit-checks root, with Bun 1.5.0 and Git installed, run

```sh
set -eu
patch="$PWD/patches/minuit2-rs/astronomy/astronomy.patch"
tasks="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks"
mkdir -p "$tasks"
work=$(mktemp -d "$tasks/astronomy.XXXXXXXX")
trap 'rm -r "$work"' EXIT
rev=815880c43a2d68537b2bad3bd9d9b34cdf08c455
curl -fsSL "https://codeload.github.com/machine-made/minuit2-rs/tar.gz/$rev" -o "$work/src.tgz"
tar xf "$work/src.tgz" -C "$work" --strip-components=1
(
    cd "$work"
    git apply --check "$patch"
    git apply "$patch"
    cd web
    bun install --frozen-lockfile --ignore-scripts
    bun test src/components/MainChart.test.tsx
)
```

On macOS arm64 the time-view test failed on the PR head and both chart tests passed after applying the patch. A separate check rendered the SVG with the WASM fit and verified all 27 tick positions. This checks generated markup without opening a browser.

The [web check](https://github.com/machine-made/minuit2-rs/blob/815880c43a2d68537b2bad3bd9d9b34cdf08c455/web/README.md#L48-L63) passed formatting, types, the WASM build and size limits. One unrelated [CDP test](https://github.com/machine-made/minuit2-rs/blob/815880c43a2d68537b2bad3bd9d9b34cdf08c455/web/scripts/cdp.test.ts#L87-L98) assumes `/bin/true` and failed before and after. Using `/usr/bin/true` in a temporary copy gave 30/30 passes. That portability change is outside this patch.
