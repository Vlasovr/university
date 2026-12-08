cmake_minimum_required(VERSION 3.16)
project(Lab2_MatrixVectorization LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

if(NOT CMAKE_CONFIGURATION_TYPES AND NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release CACHE STRING "Build type (Release required)" FORCE)
endif()

set(LAB2_MAT_N 1536 CACHE STRING "Compile-time square matrix size MAT_N")

add_executable(matmul_vec
    src/main.cpp
    src/matmul_naive.cpp
    src/matmul_scalar.cpp
    src/matmul_autovec.cpp
    src/matmul_simd.cpp
)

target_include_directories(matmul_vec PRIVATE src)
target_compile_definitions(matmul_vec PRIVATE MAT_N=${LAB2_MAT_N} NDEBUG)

if(MSVC)
    target_compile_options(matmul_vec PRIVATE /W4 /O2 /fp:precise)
    # На x64 MSVC не предоставляет штатного флага -fno-vectorize; используем
    # LAB2_DISABLE_AUTOVEC (#pragma loop(no_vector)) и отчёт /Qvec-report:2.
    set_source_files_properties(src/matmul_naive.cpp src/matmul_scalar.cpp
        PROPERTIES
            COMPILE_DEFINITIONS "LAB2_DISABLE_AUTOVEC=1"
            COMPILE_OPTIONS "/Qvec-report:2")
    set_source_files_properties(src/matmul_autovec.cpp
        PROPERTIES COMPILE_OPTIONS "/Qvec-report:2")
elseif(CMAKE_CXX_COMPILER_ID MATCHES "Clang")
    target_compile_options(matmul_vec PRIVATE -Wall -Wextra -Wpedantic -O3 -ffp-contract=off)
    if(CMAKE_SYSTEM_PROCESSOR MATCHES "arm64|aarch64")
        target_compile_definitions(matmul_vec PRIVATE LAB2_USE_FMA=1)
    endif()
    set_source_files_properties(src/matmul_naive.cpp src/matmul_scalar.cpp
        PROPERTIES COMPILE_OPTIONS "-fno-vectorize;-fno-slp-vectorize")
    set_source_files_properties(src/matmul_autovec.cpp
        PROPERTIES COMPILE_OPTIONS "-fvectorize;-fslp-vectorize;-Rpass=loop-vectorize")
else() # GCC
    target_compile_options(matmul_vec PRIVATE -Wall -Wextra -Wpedantic -O3 -ffp-contract=off)
    if(CMAKE_SYSTEM_PROCESSOR MATCHES "arm64|aarch64")
        target_compile_definitions(matmul_vec PRIVATE LAB2_USE_FMA=1)
    endif()
    set_source_files_properties(src/matmul_naive.cpp src/matmul_scalar.cpp
        PROPERTIES COMPILE_OPTIONS "-fno-tree-vectorize;-fno-tree-slp-vectorize")
    set_source_files_properties(src/matmul_autovec.cpp
        PROPERTIES COMPILE_OPTIONS "-ftree-vectorize;-fopt-info-vec-optimized")
endif()
