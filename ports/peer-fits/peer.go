package main

import (
	"bufio"
	"fmt"
	"log"
	"os"
	"strconv"
	"strings"

	minuit "github.com/empack/minuit2go/pkg"
)

type objective struct {
	name  string
	calls [][]float64
}

func (f *objective) ValueOf(p []float64) float64 {
	f.calls = append(f.calls, append([]float64(nil), p...))
	result := 0.0
	if f.name == "quad4" {
		for _, x := range p {
			result += x * x
		}
	} else {
		for i := 1; i < len(p); i++ {
			x := p[i-1]
			a, b := p[i]-x*x, 1-x
			result += 100*a*a + b*b
		}
	}
	return result
}

func integer(text string) int {
	value, err := strconv.Atoi(text)
	if err != nil {
		log.Fatal(err)
	}
	return value
}

func number(text string) float64 {
	value, err := strconv.ParseFloat(text, 64)
	if err != nil {
		log.Fatal(err)
	}
	return value
}

func vector(text string) []float64 {
	var values []float64
	for _, s := range strings.Split(text, ",") {
		values = append(values, number(s))
	}
	return values
}

func main() {
	file, err := os.Open(os.Args[1])
	if err != nil {
		log.Fatal(err)
	}
	defer file.Close()
	input := bufio.NewScanner(file)
	for input.Scan() {
		fields := strings.Split(input.Text(), "\t")
		f := &objective{name: fields[0]}
		fit := minuit.NewMnMigradWithParErrStrategy(f, vector(fields[4]), vector(fields[5]), integer(fields[1]))
		m, err := fit.MinimizeWithMaxfcnToler(integer(fields[3]), number(fields[2]))
		if err != nil {
			fmt.Printf("ERROR\tgo\t%s\t%s\n", f.name, err)
			continue
		}
		fmt.Printf("RESULT\tgo\t%s\t%t\t%g\t%g\t%d\t%d", f.name, m.IsValid(), m.Fval(), m.Edm(), m.Nfcn(), len(f.calls))
		for _, x := range m.UserState().Params() {
			fmt.Printf("\t%g", x)
		}
		fmt.Println()
		for i, call := range f.calls {
			fmt.Printf("FCN\tgo\t%s\t%d", f.name, i)
			for _, x := range call {
				fmt.Printf("\t%g", x)
			}
			fmt.Println()
		}
	}
	if err := input.Err(); err != nil {
		log.Fatal(err)
	}
}
