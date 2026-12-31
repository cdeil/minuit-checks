cmake_minimum_required(VERSION 3.15)
project(Minuit2MPIAudit LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_EXTENSIONS OFF)

find_package(Minuit2 CONFIG REQUIRED)
set(BUILD_GMOCK OFF CACHE BOOL "")
add_subdirectory("${GTEST_SOURCE}" googletest)

add_executable(unit "${TEST_SOURCE}")
target_link_libraries(unit PRIVATE Minuit2::Minuit2 GTest::gtest_main)

if(minuit2_mpi)
    add_executable(mpi-fit mpi-fit.cxx)
    target_link_libraries(mpi-fit PRIVATE Minuit2::Minuit2)

    add_executable(mpi-partitions mpi-partitions.cxx)
    target_include_directories(mpi-partitions PRIVATE "${MINUIT2_SOURCE}/src")
    target_link_libraries(mpi-partitions PRIVATE Minuit2::Minuit2)
endif()
