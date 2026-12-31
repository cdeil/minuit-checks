# Programs behind the recorded plots

The website shows some fits that were recorded once, with ROOT Minuit2 at the time of [#24707](https://github.com/root-project/root/pull/24707). These programs made the recordings. They need a ROOT clone that has the commits 13fa475 and 69784e8 (`git fetch origin refs/pull/24707/head`), CMake and a C++17 compiler. `root` is the path of the clone.

| Page | Data | Command |
|---|---|---|
| [A fit that stops at the wrong limit](https://christophdeil.com/minuit-checks/transforms/turn.html) | `docs/transforms/turn.json` | `checks/root/boundary/trace.sh "$root"` |
| [Angle from the closer limit](https://christophdeil.com/minuit-checks/scaling/angle.html) | `docs/scaling/angle.json` | `checks/root/coordinates/run.sh "$root" > rows`, then `node checks/root/coordinates/record.mjs rows` |
| [Counting photons near zero](https://christophdeil.com/minuit-checks/scaling/photons.html) | `docs/scaling/photons.json` | `checks/root/minos/run.sh rows`, then `node checks/root/minos/record.mjs rows` |
| [Scaling](https://christophdeil.com/minuit-checks/scaling/) | `docs/scaling/measurements.json` | see [checks/scaling](../scaling/) |
| [Alternatives to the sine](https://christophdeil.com/minuit-checks/transforms/maps.html) | `docs/transforms/maps.json` | see [checks/maps](../maps/) |

What became of the ideas tested there is in [the list of experiments](../../notes/experiments.md#limits).
