# Evaluate the exact input vectors written by paired.py. One row per local fit.
include(joinpath(@__DIR__, "..", "ports", "multistart.jl"))

function replay(row)
    name, seed, index, mode, rest... = split(row, ',')
    case = only(c for c in cases if c[1] == name)
    # Reuse the local evaluator, which counts every callback and checks constraints.
    start = parse.(Float64, rest)
    trial = (case[1:3]..., start, case[5:end]...)
    run_case(trial, "local", mode == "1", 0, 0.0, parse(Int, seed))
end

for row in eachline(ARGS[1])
    replay(row)
end
