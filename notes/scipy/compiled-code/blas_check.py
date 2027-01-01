"""Write blas_check.c: a preload library that checks every array argument of the
BLAS and LAPACK calls in scipy/optimize/src against the AddressSanitizer shadow
memory, and then calls the real routine. OpenBLAS itself is not instrumented, so
without this an access out of bounds inside BLAS stays invisible."""
# name: (C arguments, [checks]). V = vector (n, ptr, inc), M = matrix (m, n, ptr, lda)
C, I, D = "char*", "int*", "double*"
T = "(*side=='L'||*side=='l')"
R = {
 "daxpy": ("void", [(I,"n"),(D,"a"),(D,"x"),(I,"ix"),(D,"y"),(I,"iy")], ["V(*n,x,*ix)","V(*n,y,*iy)"]),
 "dscal": ("void", [(I,"n"),(D,"a"),(D,"x"),(I,"ix")], ["V(*n,x,*ix)"]),
 "dcopy": ("void", [(I,"n"),(D,"x"),(I,"ix"),(D,"y"),(I,"iy")], ["V(*n,x,*ix)","V(*n,y,*iy)"]),
 "dnrm2": ("double", [(I,"n"),(D,"x"),(I,"ix")], ["V(*n,x,*ix)"]),
 "ddot": ("double", [(I,"n"),(D,"x"),(I,"ix"),(D,"y"),(I,"iy")], ["V(*n,x,*ix)","V(*n,y,*iy)"]),
 "dgelsy": ("void", [(I,"m"),(I,"n"),(I,"k"),(D,"a"),(I,"la"),(D,"b"),(I,"lb"),(I,"p"),(D,"rc"),(I,"rk"),(D,"w"),(I,"lw"),(I,"info")],
   ["M(*m,*n,a,*la)","M((*m>*n?*m:*n),*k,b,*lb)","V(*lw,w,1)","VI(*n,p)"]),
 "dgemv": ("void", [(C,"t"),(I,"m"),(I,"n"),(D,"al"),(D,"a"),(I,"la"),(D,"x"),(I,"ix"),(D,"be"),(D,"y"),(I,"iy")],
   ["if(*m>0&&*n>0){int tr=!(*t=='N'||*t=='n');M(*m,*n,a,*la);V(tr?*m:*n,x,*ix);V(tr?*n:*m,y,*iy);}"]),
 "dgeqr2": ("void", [(I,"m"),(I,"n"),(D,"a"),(I,"la"),(D,"tau"),(D,"w"),(I,"info")],
   ["M(*m,*n,a,*la)","V(*m<*n?*m:*n,tau,1)","V(*n,w,1)"]),
 "dgerq2": ("void", [(I,"m"),(I,"n"),(D,"a"),(I,"la"),(D,"tau"),(D,"w"),(I,"info")],
   ["M(*m,*n,a,*la)","V(*m<*n?*m:*n,tau,1)","V(*m,w,1)"]),
 "dlarf": ("void", [(C,"side"),(I,"m"),(I,"n"),(D,"v"),(I,"iv"),(D,"tau"),(D,"c"),(I,"lc"),(D,"w")],
   [f"V({T}?*m:*n,v,*iv)","M(*m,*n,c,*lc)",f"V({T}?*n:*m,w,1)"]),
 "dlarfgp": ("void", [(I,"n"),(D,"a"),(D,"x"),(I,"ix"),(D,"tau")], ["V(1,a,1)","V(*n-1,x,*ix)"]),
 "dorm2r": ("void", [(C,"side"),(C,"t"),(I,"m"),(I,"n"),(I,"k"),(D,"a"),(I,"la"),(D,"tau"),(D,"c"),(I,"lc"),(D,"w"),(I,"info")],
   [f"M({T}?*m:*n,*k,a,*la)","V(*k,tau,1)","M(*m,*n,c,*lc)",f"V({T}?*n:*m,w,1)"]),
 "dormr2": ("void", [(C,"side"),(C,"t"),(I,"m"),(I,"n"),(I,"k"),(D,"a"),(I,"la"),(D,"tau"),(D,"c"),(I,"lc"),(D,"w"),(I,"info")],
   [f"M(*k,{T}?*m:*n,a,*la)","V(*k,tau,1)","M(*m,*n,c,*lc)",f"V({T}?*n:*m,w,1)"]),
 "dtpmv": ("void", [(C,"u"),(C,"t"),(C,"d"),(I,"n"),(D,"ap"),(D,"x"),(I,"ix")], ["V(*n*(*n+1)/2,ap,1)","V(*n,x,*ix)"]),
 "dtpsv": ("void", [(C,"u"),(C,"t"),(C,"d"),(I,"n"),(D,"ap"),(D,"x"),(I,"ix")], ["V(*n*(*n+1)/2,ap,1)","V(*n,x,*ix)"]),
 "dtrsm": ("void", [(C,"side"),(C,"u"),(C,"t"),(C,"d"),(I,"m"),(I,"n"),(D,"al"),(D,"a"),(I,"la"),(D,"b"),(I,"lb")],
   [f"if(*m>0&&*n>0){{TR(*u,{T}?*m:*n,a,*la);M(*m,*n,b,*lb);}}"]),
 "dtrsv": ("void", [(C,"u"),(C,"t"),(C,"d"),(I,"n"),(D,"a"),(I,"la"),(D,"x"),(I,"ix")], ["TR(*u,*n,a,*la)","V(*n,x,*ix)"]),
 "dpotrf": ("void", [(C,"u"),(I,"n"),(D,"a"),(I,"la"),(I,"info")], ["TR(*u,*n,a,*la)"]),
 "dtrtrs": ("void", [(C,"u"),(C,"t"),(C,"d"),(I,"n"),(I,"k"),(D,"a"),(I,"la"),(D,"b"),(I,"lb"),(I,"info")],
   ["TR(*u,*n,a,*la)","M(*n,*k,b,*lb)"]),
}
print('''#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <stddef.h>
void *__asan_region_is_poisoned(void *, size_t);
void __sanitizer_print_stack_trace(void);
static void *lib(void) {
    static void *h;
    if (!h) { h = dlopen(getenv("REAL_BLAS"), RTLD_NOW | RTLD_LOCAL); if (!h) { fprintf(stderr, "blas_check: %s\\n", dlerror()); abort(); } }
    return h;
}
static void bad(const char *f, const char *arg, int line) {
    fprintf(stderr, "ERROR: BLAS-CHECK: %s: out-of-bounds argument: %s\\n", f, arg);
    __sanitizer_print_stack_trace();
}
static int vec(ptrdiff_t n, void *p, ptrdiff_t inc, size_t sz) {
    if (n <= 0) return 0;
    if (inc == 1) return __asan_region_is_poisoned(p, n * sz) != 0;
    for (ptrdiff_t i = 0; i < n; i++) if (__asan_region_is_poisoned((char *)p + i * inc * sz, sz)) return 1;
    return 0;
}
static int mat(ptrdiff_t m, ptrdiff_t n, double *a, ptrdiff_t lda) {
    if (m <= 0) return 0;
    for (ptrdiff_t j = 0; j < n; j++) if (vec(m, a + j * lda, 1, 8)) return 1;
    return 0;
}
static int tri(char u, ptrdiff_t n, double *a, ptrdiff_t lda) {
    for (ptrdiff_t j = 0; j < n; j++)
        if ((u == 'U' || u == 'u') ? vec(j + 1, a + j * lda, 1, 8) : vec(n - j, a + j + j * lda, 1, 8)) return 1;
    return 0;
}
#define V(n, p, i) if (vec(n, p, i, 8)) bad(__func__, #p "[" #n "]", __LINE__)
#define VI(n, p) if (vec(n, p, 1, 4)) bad(__func__, #p "[" #n "]", __LINE__)
#define M(m, n, a, l) if (mat(m, n, a, l)) bad(__func__, #a "[" #m "," #n "]", __LINE__)
#define TR(u, n, a, l) if (tri(u, n, a, l)) bad(__func__, #a "[" #n "," #n "] triangle", __LINE__)
''')
for name, (ret, args, checks) in R.items():
    sig = ", ".join(f"{t} {a}" for t, a in args)
    call = ", ".join(a for _, a in args)
    print(f"{ret} scipy_{name}_({sig}) {{")
    print(f"    static {ret} (*real)({', '.join(t for t, _ in args)});")
    print(f'    if (!real) *(void **)&real = dlsym(lib(), "scipy_{name}_");')
    for c in checks: print("    " + c + ("" if c.endswith("}") else ";"))
    print(f"    {'return ' if ret != 'void' else ''}real({call});\n}}")
