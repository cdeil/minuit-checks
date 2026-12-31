using ForwardDiff, NativeMinuit

VERSION == v"1.13.5" || error("Julia 1.13.5 required for this replay")
pkgversion(NativeMinuit) == v"0.8.1" || error("NativeMinuit 0.8.1 required")
pkgversion(ForwardDiff) == v"1.5.1" || error("ForwardDiff 1.5.1 required")

as_floats(s) = isempty(s) ? Float64[] : parse.(Float64, split(s, ','))
out(x::AbstractArray) = join(x, ',')
out(x) = x
record(items...) = println(join(out.(items), '\t'))

function make_cost(case, model_calls, integral_calls)
    (; kind, x, y, sigma, mask) = case
    function model(f)
        return function (t, p)
            model_calls[] += 1
            return f(t, p)
        end
    end
    if kind == "least_squares"
        return LeastSquares(x, y, sigma, model((t, p) -> p[1] * exp(-exp(p[2]) * t)))
    elseif kind == "unbinned"
        logpdf(t, p) = -0.5 * log(2pi) - p[2] - 0.5 * ((t - p[1]) * exp(-p[2]))^2
        return UnbinnedNLL(x, model(logpdf); log=true)
    elseif kind == "extended_unbinned"
        log_density(t, p) = p[2] + p[1] + (exp(p[1]) - 1) * log(t)
        function total(p)
            integral_calls[] += 1
            return exp(p[2])
        end
        return ExtendedUnbinnedNLL(x, model(log_density), total; log=true)
    end
    function cdf(t, p)
        a = exp(p[1])
        mass = t^a
        if kind in ("binned_window", "binned_accepted")
            lo, hi = first(x)^a, last(x)^a
            mass = (mass - lo) / (hi - lo)
        end
        return kind in ("binned_rate", "binned_accepted") ? exp(p[2]) * mass : mass
    end
    if kind in ("binned_rate", "binned_accepted")
        return ExtendedBinnedNLL(y, x, model(cdf))
    end
    return BinnedNLL(y, x, model(cdf); mask)
end

function fit(case, mode)
    model_calls, integral_calls = Ref(0), Ref(0)
    cost = make_cost(case, model_calls, integral_calls)
    scale = errordef(cost)
    normalized(p) = cost(p) / scale
    start_f = normalized(case.start)
    start_g = ForwardDiff.gradient(normalized, case.start)
    model_calls[] = integral_calls[] = 0

    fcn_calls, grad_calls, dual_calls, same_point = Ref(0), Ref(0), Ref(0), Ref(0)
    last_fcn = nothing
    function f(p)
        last_fcn = copy(p)
        fcn_calls[] += 1
        return normalized(p)
    end
    function dual_cost(p)
        dual_calls[] += 1
        return normalized(p)
    end
    function g(p)
        same_point[] += p == last_fcn
        last_fcn = nothing
        grad_calls[] += 1
        return ForwardDiff.gradient(dual_cost, p)
    end
    m = Minuit(f, case.start; error=case.step, limits=case.limits, up=1.0,
               strategy=1, tol=0.001, grad=mode == "numeric" ? nothing : g,
               check_gradient=mode == "checked")
    previous = zeros(Int, 9)
    function stage(name; endpoints=Float64[], bound_valid=Bool[])
        now = [m.nfcn, m.ngrad, fcn_calls[], grad_calls[], model_calls[], 0, dual_calls[],
               integral_calls[], same_point[]]
        delta = now .- previous
        previous = now
        cov = m.covariance
        matrix = isnothing(cov) ? Float64[] : vec([cov[i, j] for i in 1:m.ndim, j in 1:m.ndim])
        record(case.name, mode, name, m.valid, delta..., m.fval, start_f, start_g,
               collect(m.values), collect(m.errors), matrix, endpoints, bound_valid)
    end
    migrad!(m; iterate=1, use_simplex=false, maxfcn=4000)
    stage("migrad")
    hesse(m)
    stage("hesse")
    if mode != "checked" && case.kind != "binned_raw"
        j = case.profile
        try
            minos!(m, j; maxcall=4000)
        catch err
            if m.ndim == 1 && err isa ArgumentError &&
                    err.msg == "function_cross_external requires n_free > 1"
                stage("minos-unsupported")
                return nothing
            end
            rethrow()
        end
        e = m.minos_errors[j]
        stage("minos"; endpoints=m.values[j] .+ [e.lower, e.upper],
              bound_valid=[e.lower_valid, e.upper_valid])
    end
    return nothing
end

record("case", "mode", "stage", "valid", "nfcn", "ngrad", "fcn", "grad",
       "model", "model_grad", "dual", "integral", "same_point", "fval", "start_f", "start_g",
       "x", "errors", "cov", "endpoints", "bound_valid")
for line in eachline(only(ARGS))
    fields = split(line, '\t')
    name, kind = fields[1:2]
    start, step, low, high, x, y, sigma = as_floats.(fields[3:9])
    mask = isempty(fields[10]) ? nothing : as_floats(fields[10]) .== 1
    profile = parse(Int, fields[11])
    case = (; name, kind, start, step, limits=collect(zip(low, high)), x, y, sigma, mask, profile)
    for mode in ("numeric", "gradient", "checked")
        fit(case, mode)
    end
end
