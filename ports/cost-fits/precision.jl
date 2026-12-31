using ForwardDiff, NativeMinuit

# q measures the expected count's displacement from n in units of sqrt(n).
for n in (1e6, 1e8, 1e10, 1e14)
    c = ExtendedBinnedNLL([n], [0.0, 1.0], (x, p) -> (n + sqrt(n) * p[1]) * x)
    function official(p)
        return c(p) / errordef(c)
    end
    # Series for 2n(r - log1p(r)), with r = q/sqrt(n).
    function stable(p)
        q = only(p)
        r = q / sqrt(n)
        return q^2 * (1 - 2r / 3 + r^2 / 2 - 2r^3 / 5 + r^4 / 3)
    end
    for (mode, f) in (("cost", official), ("series", stable))
        m = Minuit(f, [3.2]; grad=p -> ForwardDiff.gradient(f, p), check_gradient=false,
                   error=[0.2], strategy=1, tol=0.001)
        migrad!(m; iterate=1, use_simplex=false, maxfcn=4000)
        valid_migrad = m.valid
        fcn_migrad, grad_migrad = m.nfcn, m.ngrad
        hesse(m)
        println(join((Int(n), mode, f([1.0]), m.values[1], m.errors[1], valid_migrad,
                      m.valid, m.accurate, fcn_migrad, grad_migrad,
                      m.nfcn - fcn_migrad, m.ngrad - grad_migrad), '\t'))
    end
end

# A generic quadratic isolates the one-free-parameter MINOS limitation.
for (limits, message) in (
    (nothing, "MINOS requires n > 1 free parameters"),
    ([(-2.0, 2.0)], "function_cross_external requires n_free > 1"),
)
    m = Minuit(p -> p[1]^2, [0.2]; limits, tol=0.001)
    migrad!(m; iterate=1, use_simplex=false)
    hesse(m)
    @assert m.valid
    result = try
        minos!(m, 1)
    catch e
        e
    end
    @assert result isa ArgumentError && result.msg == message
end
