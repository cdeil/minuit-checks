// SPDX-License-Identifier: GPL-2.0-or-later
#include "f2c.h"
extern int runfit_(int *, double *, double *, double *, double *);
double *run(int method, double x, double y, double upper) {
    static double result[15];
    runfit_(&method, &x, &y, &upper, result);
    return result;
}
__attribute__((import_module("env"),import_name("visit")))
extern void visit(double, double, double);
int record_(double *x, double *y, double *f) { visit(*x, *y, *f); return 0; }

// MINUIT uses formatted writes only for diagnostics, including warning strings.
int s_wsfe(cilist *unit) { return 0; }
int e_wsfe(void) { return 0; }
int s_wsfi(icilist *unit) { return 0; }
int e_wsfi(void) { return 0; }
int do_fio(integer *n, char *s, ftnlen len) { return 0; }
