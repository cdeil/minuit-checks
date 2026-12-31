use minuit2::{FCN, MnMigrad};
use std::cell::RefCell;

struct Objective<'a> {
    name: &'a str,
    calls: RefCell<Vec<Vec<f64>>>,
}

impl FCN for Objective<'_> {
    fn value(&self, p: &[f64]) -> f64 {
        self.calls.borrow_mut().push(p.to_vec());
        if self.name == "quad4" {
            return p.iter().map(|x| x * x).sum();
        }
        p.windows(2)
            .map(|w| {
                let a = w[1] - w[0] * w[0];
                let b = 1.0 - w[0];
                100.0 * a * a + b * b
            })
            .sum()
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let input = std::fs::read_to_string(std::env::args().nth(1).ok_or("cases file required")?)?;
    for line in input.lines() {
        let fields: Vec<_> = line.split('\t').collect();
        let f = Objective {
            name: fields[0],
            calls: RefCell::new(Vec::new()),
        };
        let mut migrad = MnMigrad::new()
            .with_strategy(fields[1].parse()?)
            .tolerance(fields[2].parse()?);
        let maxcalls: usize = fields[3].parse()?;
        if maxcalls > 0 {
            migrad = migrad.max_fcn(maxcalls);
        }
        for (i, (x, step)) in fields[4].split(',').zip(fields[5].split(',')).enumerate() {
            migrad = migrad.add(format!("p{i}"), x.parse()?, step.parse()?);
        }
        let m = migrad.minimize(&f);
        print!(
            "RESULT\trust\t{}\t{}\t{}\t{}\t{}\t{}",
            f.name,
            m.is_valid(),
            m.fval(),
            m.edm(),
            m.nfcn(),
            f.calls.borrow().len()
        );
        for x in m.params() {
            print!("\t{x}");
        }
        println!();
        for (i, call) in f.calls.into_inner().iter().enumerate() {
            print!("FCN\trust\t{}\t{i}", f.name);
            for x in call {
                print!("\t{x}");
            }
            println!();
        }
    }
    Ok(())
}
