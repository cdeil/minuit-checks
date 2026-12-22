#include <unistd.h>
#include <string>
#include "Minuit2/MnMatrix.h"
#include <cstdlib>
#include <utility>
int main(){using namespace ROOT::Minuit2; for(int i=0;i<1000;i++){LASymMatrix a(100),b(100); a=std::move(b);LAVector c(100),d(100); c=std::move(d);} system(("leaks "+std::to_string(getpid())+" | grep 'leaks for'").c_str());}

#include "Math/Util.h"
ROOT::Math::Util::TimingScope::TimingScope(std::function<void(std::string const &)> p, std::string const &m):fBegin{std::chrono::steady_clock::now()},fPrinter{p},fMessage{m}{}
ROOT::Math::Util::TimingScope::~TimingScope(){}
