void allfixed_fits()
{
   TH1D h("h", "h", 40, -5, 5);
   h.Sumw2();
   TRandom3 rng(1);
   for (int i = 0; i < 5000; ++i)
      h.Fill(rng.Gaus(0.2, 1.1), rng.Uniform(0.5, 2.5));

   TF1 f("f", "gaus", -5, 5);
   f.SetParameters(900., 0.2, 1.1);
   for (int i = 0; i < 3; ++i)
      f.FixParameter(i, f.GetParameter(i));

   // 1. weighted likelihood fit with the default algorithm
   ROOT::Math::MinimizerOptions::SetDefaultMinimizer("Minuit2", "Migrad");
   int status = h.Fit(&f, "B0WL");
   std::cout << "Migrad, option WL: status " << status << std::endl;

   // 2. Simplex with HESSE errors
   ROOT::Math::MinimizerOptions::SetDefaultMinimizer("Minuit2", "Simplex");
   status = h.Fit(&f, "B0QE");
   std::cout << "Simplex, option E: status " << status << std::endl;
}
