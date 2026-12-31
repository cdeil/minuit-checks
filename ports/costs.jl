# Run with NativeMinuit v0.8.1 and ForwardDiff 1.5.1 in the Julia environment.
using ForwardDiff, NativeMinuit

const X = [0.08, 0.21, 0.52, 0.93]
const Y = [0.3, 0.4, 0.15, 0.7]
const ERROR = [0.3, 0.2, 0.5, 0.4]
const EDGES = [0.0, 0.1, 0.4, 0.7, 1.0]
const COUNTS = [7.0, 0.0, 10.0, 3.0]

model(x, p) = p[1] + p[2] * x
pdf(x, p) = 1 + p[1] * (2x - 1)
cdf(x, p) = x + p[1] * (x^2 - x)
scaled_pdf(x, p) = exp(p[2]) * pdf(x, p)
scaled_cdf(x, p) = exp(p[2]) * cdf(x, p)
integral(p) = exp(p[2])

function check(label, mask_name, cost, p; fit=false)
    m = Minuit(cost, p; strategy=2)
    f = cost(p) / errordef(cost)
    grad = ForwardDiff.gradient(cost, p) / errordef(cost)
    result = fill("", 4)
    if fit
        m.limits[1] = (-0.95, 0.95)
        migrad!(m)
        hesse(m)
        result = Any[m.valid, m.fval / errordef(cost), m.values[1], m.errors[1]]
    end
    println(join((label, mask_name, m.ndata, f, grad[1], length(grad) == 2 ? grad[2] : "",
                  result...), ','))
end

println("cost,mask,ndata,normalized_value,g1,g2,valid,normalized_fmin,x1,error1")
for (name, mask) in (("all", nothing), ("subset", [true, false, true, false]),
                    ("one", [false, false, true, false]), ("empty", falses(4)))
    fit = name in ("all", "subset")
    lsq = LeastSquares(X, Y, ERROR, model; mask, name=[:theta, :slope])
    un = UnbinnedNLL(X, pdf; mask, name=[:theta])
    check("least_squares", name, lsq, [0.14, 0.23]; fit)
    check("unbinned", name, un, [0.14]; fit)
    check("unbinned_log", name, UnbinnedNLL(X, (x, p) -> log(pdf(x, p)); log=true, mask), [0.14]; fit)
    check("extended_unbinned", name, ExtendedUnbinnedNLL(X, scaled_pdf, integral; mask), [0.14, log(4.0)]; fit)
    check("binned", name, BinnedNLL(COUNTS, EDGES, cdf; mask), [0.14]; fit)
    check("extended_binned", name, ExtendedBinnedNLL(COUNTS, EDGES, scaled_cdf; mask), [0.14, log(20.0)]; fit)
    check("mixed", name, lsq + un, [0.14, 0.23]; fit)
end

check("binned", "zero_counts", BinnedNLL(zeros(4), EDGES, cdf), [0.14])
check("extended_binned", "zero_counts", ExtendedBinnedNLL(zeros(4), EDGES, scaled_cdf), [0.14, log(20.0)])
for rate in (5.0, 1.e-300, 0.0)
    check("extended_binned", "rate_$(rate)", ExtendedBinnedNLL([7.0], [0.0, 1.0], (x, p) -> x * p[1]), [rate])
end
for scale in (1.0, 10.0)
    lsq = LeastSquares(X, Y, ERROR, model; name=[:theta, :slope])
    un = UnbinnedNLL(scale .* X, (x, p) -> pdf(x / scale, p) / scale; name=[:theta])
    check("mixed", "units_$(scale)", lsq + un, [0.14, 0.23]; fit=true)
end
