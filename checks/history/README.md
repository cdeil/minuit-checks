# MINUIT history

The [interactive history](../../docs/history/index.html) reads [activity.json](../../docs/history/activity.json). From the repository root, use Python 3.10+ and a recent Git with partial clone support.

```sh
python3 checks/history/build.py --check
python3 checks/history/build.py  # regenerate
```

Both commands fetch public revisions pinned in [build.py](build.py). Allow around 200 MB of temporary space under `$MINUIT_CHECKS_DATA/tasks/history`, defaulting to `~/data/minuit-checks/tasks/history`. The builder removes its bare repositories on exit.

## Git records

| Project | First commit in scope | Snapshot | Non-merge commits | Author names |
| --- | --- | --- | ---: | ---: |
| [ROOT](https://github.com/root-project/root/tree/b20684f4eb9675ce53cd568907f5441e289fed15/math/minuit2) | 2005-10-27 | 2026-12-18 | 527 | 50 |
| [iminuit](https://github.com/scikit-hep/iminuit/tree/382dc9c54cd93ac9aa3e250bfe1020241637b0a4) | 2012-05-08 | 2026-12-20 | 1,533 | 52 |
| [minuit2-rs](https://github.com/machine-made/minuit2-rs/tree/bf6f3680fa36c62ff5e6a6198c731d9e69324828) | 2026-02-09 | 2026-12-16 | 289 | 7 |

ROOT covers only `minuit2/` and `math/minuit2/`, across the [2008 directory move](https://github.com/root-project/root/commit/a446719c104c411839f92ce960cf458842ae212f). The other histories include the entire repository. Squashed work counts once. Merge commits and any work unique to those merges are excluded. Commits reachable through a merge still count.

Each entry in `projects[].commits` holds the committer’s local YYYYMMDD, index into `authors`, bit mask over `groups` and 12-digit commit prefix. The list preserves Git author labels, so aliases can appear separately. The optional bot filter excludes names ending in `[bot]`. In the Rust history that excludes 130 of 289 commits.

Each path is assigned to its first matching group by `component()`. A commit can touch multiple groups. Header and source edits in the same group count once together. The two empty iminuit commits count only toward the total. Group names summarize filenames, so a change to an algorithm through a shared helper can appear under “Other engine”. This measures change frequency. Code moves, automated edits and release activity all contribute.

## Source archives

The [CERNLIB snapshot](https://github.com/apc-llc/cernlib/tree/ef83476ab09eed4972aff95685fcb27c24e6a18c/2006/src/packlib/minuit/code) preserves CVS logs in all 63 `.F` files. Each `fortran.files` record contains the revision date, CVS login, revision number and line in the archived file. The 63 entries dated 1996-03-07 at 1.1.1.1 form the bulk import. Fifteen subsequent file revisions span 12 files, including one branch revision in MNINIT. Repeated log messages across files can represent one change. Missing history before import and after the last recorded revision remains unknown.

For the 1975 deck and 96.03 comparison, see [the native replay](../minuit2-limits/replay.sh). To inspect ROOT’s first imported archive without unpacking it to disk, run

```sh
curl -fsSL https://raw.githubusercontent.com/root-project/root/1a60f564e9a274f270ed1f96d071b4be331954fa/minuit2/src/Minuit-1_7_6.tar.gz |
  tar -xzOf - Minuit-1_7_6/src/SinParameterTransformation.cpp
```

Lines 11–33 already contain the squared threshold and disabled warning prints. The [November 2005 source](https://github.com/root-project/root/blob/ce5ed9fbc57a4a39f9b0e56d7ba34566f3e36579/minuit2/src/SinParameterTransformation.cxx#L25-L53) shows the same behaviour.

## Issue threads

The dated changelog is hand-selected. Regenerate the separate topic sample with Node 24 and an authenticated GitHub CLI using `node checks/history/topics.mjs`. Its issue queries and chosen numbers live in [topics.mjs](topics.mjs). Issue titles and search matches can change. Neither the sample nor the Git history measures defect prevalence.
