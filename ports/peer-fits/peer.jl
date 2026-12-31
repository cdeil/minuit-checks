using LinearAlgebra, NativeMinuit
BLAS.set_num_threads(1)

function objective(name, p)
    name == "quad4" && return sum(abs2, p)
    sum(100 * (p[i + 1] - p[i]^2)^2 + (1 - p[i])^2 for i in 1:(length(p) - 1))
end

parse_vector(values) = parse.(Float64, split(values, ','))

for line in eachline(ARGS[1])
    name, s, t, n, start, errors = split(line, '\t')
    calls = Vector{Float64}[]
    fcn(p) = (push!(calls, copy(p)); objective(name, p))
    maxfcn = parse(Int, n)
    config = (; strategy=Strategy(parse(Int, s)), tol=parse(Float64, t), storage_level=0)
    x, step = parse_vector(start), parse_vector(errors)
    m = maxfcn == 0 ? migrad(fcn, x, step; config...) : migrad(fcn, x, step; config..., maxfcn)
    println(join(("RESULT", "julia", name, is_valid(m), fval(m), edm(m), nfcn(m), length(calls), values(m)...), '\t'))
    for (i, p) in enumerate(calls)
        println(join(("FCN", "julia", name, i - 1, p...), '\t'))
    end
end
