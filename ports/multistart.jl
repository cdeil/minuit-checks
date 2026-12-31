# Run with `julia --project=<NativeMinuit environment> multistart.jl`.
using LinearAlgebra, Logging, NativeMinuit, Test

BLAS.set_num_threads(1)

function tilted_well(p)
    x, y, z = p
    u = x / 2
    (u^2 - 1)^2 + 0.3u + 2.5(y - 0.75)^2 + (z - 1)^2
end

function tilted_well_gradient(p)
    x, y, z = p
    u = x / 2
    [2u * (u^2 - 1) + 0.15, 5(y - 0.75), 2(z - 1)]
end

function tilted_himmelblau(p)
    x, y = p
    a, b = x^2 + y - 11, x + y^2 - 7
    a^2 + b^2 + 0.1x + 0.07y
end

function tilted_himmelblau_gradient(p)
    x, y = p
    a, b = x^2 + y - 11, x + y^2 - 7
    [4x * a + 2b + 0.1, 2a + 4y * b + 0.07]
end

const RASTRIGIN_WEIGHTS = [1.0, 3.0, 0.25, 2.0]

function coupled_rastrigin(p)
    sum(w * (x^2 + 10 * (1 - cospi(2x))) for (w, x) in zip(RASTRIGIN_WEIGHTS, p)) +
        0.1(p[1] + p[2])^2
end

function coupled_rastrigin_gradient(p)
    g = [w * (2x + 20π * sinpi(2x)) for (w, x) in zip(RASTRIGIN_WEIGHTS, p)]
    g[1] += 0.2(p[1] + p[2])
    g[2] += 0.2(p[1] + p[2])
    g
end

cases = (
    ("well", tilted_well, tilted_well_gradient, [1.9, -0.4, 0.4], [0.12, 0.2, 0.1],
     [(-2.8, 2.8), (-1.5, 1.5), (-1.0, 1.0)], [false, false, true]),
    ("blocked_well", tilted_well, tilted_well_gradient, [1.9, -0.4, 0.4], [0.12, 0.2, 0.1],
     [(0.2, 2.8), (-1.5, 1.5), (-1.0, 1.0)], [false, false, true]),
    ("tilted_himmelblau", tilted_himmelblau, tilted_himmelblau_gradient, [3.0, 2.0], [0.1, 0.1],
     fill((-5.0, 5.0), 2), falses(2)),
    ("coupled_rastrigin", coupled_rastrigin, coupled_rastrigin_gradient,
     [3.1, -3.3, 1.9, -1.7], fill(0.1, 4), fill((-5.12, 5.12), 4), falses(4)),
)

function run_case(case, method, use_grad, restarts, perturb, seed)
    name, f, g, start, errors, limits, fixed = case
    fcalls, gcalls = Ref(0), Ref(0)
    function check_domain(p)
        @assert all(limits[i][1] <= p[i] <= limits[i][2] for i in eachindex(p))
        @assert all(!fixed[i] || p[i] == start[i] for i in eachindex(p))
    end
    objective(p) = (fcalls[] += 1; check_domain(p); f(p))
    gradient(p) = (gcalls[] += 1; check_domain(p); g(p))
    m = Minuit(objective, start; error=errors, limits, fixed, strategy=1,
               grad=use_grad ? gradient : nothing, check_gradient=false)
    logger = Test.TestLogger(min_level=Logging.Info)
    result = with_logger(logger) do
        if method == "local"
            migrad!(m; maxfcn=1200)
            hesse(m)
            m
        else
            find_deeper_minimum(m; n_restarts=restarts, perturb, seed, max_rounds=8,
                                abs_floor=0.1, maxfcn=1200, verbose=true)
        end
    end
    rounds = count(record -> record.message == "find_deeper_minimum (perturbation)", logger.logs)
    capped = any(record -> occursin("last round was STILL improving", record.message), logger.logs)
    if method == "local"
        @assert fcalls[] == result.nfcn && gcalls[] == result.ngrad
        @assert rounds == 0
    else
        @assert m.fmin === nothing && collect(m.values) == start
        @assert rounds > 0
    end
    println(join((name, method, use_grad, restarts, perturb, seed, rounds,
                  rounds * restarts, capped, result.valid, result.fval, result.edm,
                  fcalls[], gcalls[], result.nfcn, result.ngrad, collect(result.values)...), ','))
end

if abspath(PROGRAM_FILE) == @__FILE__
    println("case,method,gradient,restarts_per_round,perturb,seed,rounds,restarts,capped,valid,fval,edm,total_fcn,total_grad,kept_fcn,kept_grad,x,y,z,w")
    for case in cases, use_grad in (false, true)
        run_case(case, "local", use_grad, 0, 0.0, 0)
        for (restarts, perturb) in ((24, 0.2), (24, 1.0), (96, 1.0)), seed in 1:8
            run_case(case, "deeper", use_grad, restarts, perturb, seed)
        end
    end
end
