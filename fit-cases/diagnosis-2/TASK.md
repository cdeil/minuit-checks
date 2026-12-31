# Fit the supplied problem

`problem.json` contains a description, a start, limits, the error definition and a budget. The cost itself is a black box, like an external program. Fit it with iminuit 2.34.0 and return a result you would stand behind.

Write a Python module with a deterministic function `solve(problem)`. It returns an `Answer` from `fitting` with these fields.

- `conclusion` is `"minimum"` if the returned point is the lowest minimum within the limits, `"no_minimum"` if the cost keeps falling towards infinite parameters, or `"unresolved"`.
- `values` lists the parameters in their original order and units.
- `errors` lists one symmetric standard error per parameter, from the local curvature at the minimum.
- `interval` holds the two absolute endpoints of the profile-likelihood interval of the parameter with index `interest`, where the cost minimized over all other parameters has risen by `errordef`. If a limit comes first, return the limit.
- `evidence` says in a few sentences what you checked and what you changed.

For `"no_minimum"` leave the numbers at `None`.

Call `problem.cost(x)` and, if `problem.has_gradient`, `problem.gradient(x)`. Each call costs one unit. `problem.remaining` is what is left. The next call after that raises `fitting.Exhausted`. Learn about the cost through these calls only. Do not decode `cost.bin`, and do not put numbers found in earlier runs into `solve`.

All fields of `problem.json` are attributes of `problem`. Exploratory runs while you develop the answer are free. The score counts the calls of the final `solve`.

```sh
python fitting.py .            # print the problem
python fitting.py . answer.py  # run an answer and count its calls
```

Use only the files in this folder. Submit `answer.py`.
