// The Minuit2 functions on the call stack, innermost first.
#pragma once
#include <cstdlib>
#include <cxxabi.h>
#include <execinfo.h>
#include <string>
inline std::string where(size_t most = 3)
{
   void *b[24]; const int n = backtrace(b, 24); char **s = backtrace_symbols(b, n); std::string r; size_t got = 0;
   for (int i = 1; i < n && got < most; ++i) {
      std::string t = s[i]; const size_t a = t.find("_ZN"); if (a == std::string::npos) continue;
      t = t.substr(a, t.find(' ', a) - a); int st; char *d = abi::__cxa_demangle(t.c_str(), nullptr, nullptr, &st);
      std::string q = d ? d : t; free(d); q = q.substr(0, q.find('('));
      const std::string pre = "ROOT::Minuit2::"; for (size_t k; (k = q.find(pre)) != std::string::npos;) q.erase(k, pre.size());
      if (q.find("MnFcn") == 0 || q.find("Minu") == std::string::npos && q.find("Calc") == std::string::npos && q.find("Line") == std::string::npos && q.find("Hesse") == std::string::npos && q.find("Seed") == std::string::npos && q.find("omputeNum") == std::string::npos) continue;
      for (char &c : q) if (c == ' ') c = '_';
      r += (r.empty() ? "" : "<") + q.substr(0, 60); ++got; }
   free(s); return r.empty() ? "-" : r;
}
