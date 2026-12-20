// Linux x86-64 experiment for large arguments in the ROOT transformation test.
// Use these two x87 instructions only for the test executable linked with --wrap.
extern "C" long double __wrap_sinl(long double x)
{
   long double result;
   asm("fsin" : "=t"(result) : "0"(x));
   return result;
}

extern "C" long double __wrap_cosl(long double x)
{
   long double result;
   asm("fcos" : "=t"(result) : "0"(x));
   return result;
}

// Compilers can combine the separate calls even when the input is unchanged.
extern "C" void __wrap_sincosl(long double x, long double *sine, long double *cosine)
{
   *sine = __wrap_sinl(x);
   *cosine = __wrap_cosl(x);
}
