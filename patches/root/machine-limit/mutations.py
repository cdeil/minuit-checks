S = "math/minuit2/src/VariableMetricBuilder.cxx"
NEW = "if (edm >= machineLimit || (ipass == 0 && edm > 10 * edmval)) {"
MUTATIONS = [
    ("stop below the machine limit, as before", S, NEW, "if (edm >= machineLimit) {"),
    ("continue on every pass", S, NEW, "if (edm >= machineLimit || edm > 10 * edmval) {"),
    ("continue on every pass but the first", S, NEW, "if (edm >= machineLimit || (ipass != 0 && edm > 10 * edmval)) {"),
    ("continue after the second pass only", S, NEW, "if (edm >= machineLimit || (ipass == 1 && edm > 10 * edmval)) {"),
    ("continue only above 100 times the tolerance", S, NEW, "if (edm >= machineLimit || (ipass == 0 && edm > 100 * edmval)) {"),
    ("continue only if also above the machine limit", S, NEW, "if (edm >= machineLimit && (ipass == 0 && edm > 10 * edmval)) {"),
    ("first pass or above the accepted EDM", S, NEW, "if (edm >= machineLimit || (ipass == 0 || edm > 10 * edmval)) {"),
    ("continue on the first pass above the tolerance itself", S, NEW, "if (edm >= machineLimit || (ipass == 0 && edm > edmval)) {"),
]
