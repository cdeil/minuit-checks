#ifndef NATIVE_CENTER_HXX
#define NATIVE_CENTER_HXX

namespace native_center {
struct Settings {
   double radius = 0.;
   bool richardson = false;
   int hessian = 0;
   int line = 0;
};
inline thread_local Settings settings;
struct Scope {
   explicit Scope(Settings value) : previous(settings) { settings = value; }
   ~Scope() { settings = previous; }
   Settings previous;
};
}

#endif
