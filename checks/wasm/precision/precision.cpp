// Build the same probes natively and for WebAssembly. Keep inputs dynamic.
#include <Minuit2/MnMachinePrecision.h>
#include <Minuit2/MnParameterTransformation.h>
#include <cmath>

#ifndef __EMSCRIPTEN__
#include <cstdio>
#endif

template <class T> int measured()
{
   volatile T one = 1;
   volatile T step = 1;
   int count = 0;
   while (one + step > one) {
      ++count;
      step = step / 2;
   }
   return count;
}

template <class T> double fraction(int method, T d)
{
   // Distances are fractions of the width, measured from the lower limit.
   if (method == 0) {
      const T u = std::asin(T(2) * d - T(1));
      return (T(1) + std::sin(u)) / T(2);
   }
   // The next two variants share an angle measured from the limit.
   const T v = std::asin(std::sqrt(d));
   if (method == 1) {
      const T u = T(2) * v - T(2) * std::atan(T(1));
      const T c = std::cos(u);
      return T(0.5) * c * c / (T(1) - std::sin(u));
   }
   if (method == 2) {
      const T s = std::sin(v);
      return s * s;
   }
   if (method == 3) {
      const T u = std::sqrt((d + T(1)) * (d + T(1)) - T(1));
      return std::sqrt(T(1) + u * u) - T(1);
   }
   const T u = std::sqrt(d * (d + T(2)));
   return u * (u / (std::sqrt(T(1) + u * u) + T(1)));
}

extern "C" int bits(int kind)
{
   return kind == 0 ? measured<float>() : kind == 1 ? measured<double>() : measured<long double>();
}

extern "C" double convert(int kind, int method, double d)
{
   // The two ROOT paths call the actual draft. MnUserTransformation stores a double.
   if (method == 5) {
      ROOT::Minuit2::SinParameterTransformation t;
      const auto u = t.Ext2int(d, 1, 0, ROOT::Minuit2::MnMachinePrecision{});
      return t.Int2ext(static_cast<double>(u), 1, 0);
   }
   if (method == 6) {
      ROOT::Minuit2::SqrtLowParameterTransformation t;
      const auto u = t.Ext2int(d, 0, ROOT::Minuit2::MnMachinePrecision{});
      return t.Int2ext(static_cast<double>(u), 0);
   }
   if (kind == 0)
      return fraction<float>(method, d);
   if (kind == 1)
      return fraction<double>(method, d);
   return fraction<long double>(method, d);
}
#ifndef __EMSCRIPTEN__
int main()
{
   std::printf("bits %d %d %d\n", bits(0), bits(1), bits(2));
   for (int kind = 0; kind < 3; ++kind) {
      for (int e = 2; e <= 36; e += 2) {
         const double d = std::pow(10., -e);
         std::printf("%d %2d", kind, e);
         for (int k = 0; k < 7; ++k)
            std::printf(" %.12g", convert(kind, k, d));
         std::puts("");
      }
   }
}
#endif
