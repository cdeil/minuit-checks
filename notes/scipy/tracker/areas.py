"""Corrected areas. The JSON has an area guessed from the title; these are fixed by hand after reading the items."""
SHORT = {'global': 'global', 'least_squares': 'least squares', 'linprog': 'linprog/milp',
         'minimize: L-BFGS-B': 'gradient minimizers', 'minimize: Nelder': 'derivative-free minimizers',
         'minimize: SLSQP': 'SLSQP', 'minimize: general': 'minimize general',
         'minimize: trust': 'trust region', 'other': 'other', 'root': 'root finding'}
FIX = {}
def put(area, *ns):
    for n in ns: FIX[n] = area
put('isotonic_regression', 25886, 25932, 24997, 24995)
put('global', 25841, 25840, 25839, 19567, 12384, 10831, 12829, 18201, 17560, 11016)
put('finite differences', 22804, 19936, 18772, 7766, 27090, 25624)
put('line search', 26386, 22550, 22544, 17822, 14542, 13695, 9812, 9068, 27365, 26869, 26453, 25397, 22865, 22551, 17733)
put('root finding', 21126, 15367, 14475, 11793, 24767, 17564, 17511, 26591, 25304, 26069, 19116, 17565, 24771)
put('linprog/milp', 18709)
put('gradient minimizers', 26038, 20213, 14046, 27491, 27203, 25451, 25583)
put('derivative-free minimizers', 1477)
put('minimize general', 27018, 13480, 8375, 6264, 27481, 25261, 8552, 8414, 25286, 18483, 23079, 22813)
put('scalar minimization', 23137, 23126)
put('package-wide', 14014, 13351, 26954, 25373)
def area(x):
    if x['number'] in FIX: return FIX[x['number']]
    for k, v in SHORT.items():
        if x['area'].startswith(k): return v
