# Small NativeMinuit v0.8.1 diagnostics, separate from the benchmark.
using NativeMinuit

function contour_budget()
    count = Ref(0)
    function objective(p)
        count[] += 1
        (p[1] - 1)^2 + (p[2] - 2)^2 + 0.5(p[3] - 3)^2
    end
    cf = CostFunction(objective, 1.0)
    fmin = migrad(cf, [0.5, 1.5, 2.5], [0.2, 0.2, 0.2]; strategy=Strategy(0))
    for budget in (1, 200, 4000)
        before = count[]
        c = contour_exact(fmin, cf, 1, 2; npoints=20, maxcalls=budget)
        println((; budget, valid=c.valid, points=length(c.points), reported=c.nfcn, actual=count[]-before))
    end
end

contour_budget()
println((; external_gap=NativeMinuit.sqrtlow_int2ext(1e-8, 0.0),
         internal_value=NativeMinuit.sqrtlow_ext2int(5e-17, 0.0)))
