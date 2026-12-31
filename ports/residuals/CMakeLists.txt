cmake_minimum_required(VERSION 3.17)
project(ResidualComparison LANGUAGES CXX)

find_package(Minuit2 CONFIG REQUIRED)
add_library(residuals_fumili SHARED root.cxx)
target_link_libraries(residuals_fumili PRIVATE Minuit2::Minuit2)
target_compile_features(residuals_fumili PRIVATE cxx_std_17)
