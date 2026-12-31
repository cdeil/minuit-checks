# Change only the origin of the free coordinates, including the box. Reuse the
# native restart algorithm and the same RNG seeds, objectives and derivatives.
include(joinpath(@__DIR__, "..", "ports", "multistart.jl"))

function translated(case, shift)
    name, f, g, start, errors, limits, fixed = case
    offset = ifelse.(fixed, 0.0, shift)
    translated_limits = [(lo + t, hi + t) for ((lo, hi), t) in zip(limits, offset)]
    ("$name@$shift", p -> f(p .- offset), p -> g(p .- offset),
     start .+ offset, errors, translated_limits, fixed)
end

println("case,method,gradient,restarts_per_round,perturb,seed,rounds,restarts,capped,valid,fval,edm,total_fcn,total_grad,kept_fcn,kept_grad,x,y,z,w")
firstseed = isempty(ARGS) ? 1 : parse(Int, ARGS[1])
lastseed = length(ARGS) < 2 ? 8 : parse(Int, ARGS[2])
for case in cases, shift in (0, 10, -10, 100), use_grad in (false, true)
    length(ARGS) >= 3 && case[1] != ARGS[3] && continue
    trial = translated(case, shift)
    run_case(trial, "local", use_grad, 0, 0.0, 0)
    for seed in firstseed:lastseed
        run_case(trial, "deeper", use_grad, 24, 1.0, seed)
    end
end
