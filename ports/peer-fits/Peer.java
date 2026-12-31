import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import org.hps.minuit.FCNBase;
import org.hps.minuit.MnMigrad;

public final class Peer {
    private static double[] parse(String values) {
        return Arrays.stream(values.split(",")).mapToDouble(Double::parseDouble).toArray();
    }

    private static double objective(String name, double[] p) {
        double result = 0;
        if (name.equals("quad4")) {
            for (double x : p) {
                result += x * x;
            }
        } else {
            for (int i = 1; i < p.length; i++) {
                double x = p[i - 1], a = p[i] - x * x, b = 1 - x;
                result += 100 * a * a + b * b;
            }
        }
        return result;
    }

    public static void main(String[] args) throws Exception {
        for (String line : Files.readAllLines(Path.of(args[0]))) {
            String[] fields = line.split("\t");
            String name = fields[0];
            ArrayList<double[]> calls = new ArrayList<>();
            FCNBase fcn = p -> {
                calls.add(p.clone());
                return objective(name, p);
            };
            MnMigrad fit = new MnMigrad(fcn, parse(fields[4]), parse(fields[5]), Integer.parseInt(fields[1]));
            var m = fit.minimize(Integer.parseInt(fields[3]), Double.parseDouble(fields[2]));
            System.out.printf("RESULT\t%s\t%s\t%b\t%s\t%s\t%d\t%d", args[1], name,
                m.isValid(), m.fval(), m.edm(), m.nfcn(), calls.size());
            for (double x : m.userState().params()) {
                System.out.printf("\t%s", x);
            }
            System.out.println();
            for (int i = 0; i < calls.size(); i++) {
                System.out.printf("FCN\t%s\t%s\t%d", args[1], name, i);
                for (double x : calls.get(i)) {
                    System.out.printf("\t%s", x);
                }
                System.out.println();
            }
        }
    }
}
