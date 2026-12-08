#pragma once

#include <cstddef>
#include <cstdint>

namespace lab2 {

// Тип элементов по варианту (гр. 250541, №4 из 13 — первая половина группы -> float).
using Scalar = float;

// Явно заданный размер квадратных матриц на этапе компиляции (требование для автовекторизации).
#ifndef MAT_N
#define MAT_N 1536
#endif
inline constexpr std::size_t kFixedN = static_cast<std::size_t>(MAT_N);

// Выравнивание массивов по размеру кэш-линии (128 Б на Apple Silicon, >= 64 Б для AVX-512/x86).
inline constexpr std::size_t kMatrixAlign = 128;

#if defined(__GNUC__) || defined(__clang__)
#define LAB2_RESTRICT __restrict__
#define LAB2_NOINLINE __attribute__((noinline))
#elif defined(_MSC_VER)
#define LAB2_RESTRICT __restrict
#define LAB2_NOINLINE __declspec(noinline)
#else
#define LAB2_RESTRICT
#define LAB2_NOINLINE
#endif

// Способ 1: классическое перемножение «в лоб» (i-j-k, строка * столбец), векторизация отключена флагами.
void matmul_naive_fixed(const Scalar* LAB2_RESTRICT a,
                        const Scalar* LAB2_RESTRICT b,
                        Scalar* LAB2_RESTRICT c) noexcept;

void matmul_naive_dyn(const Scalar* LAB2_RESTRICT a,
                      const Scalar* LAB2_RESTRICT b,
                      Scalar* LAB2_RESTRICT c,
                      std::size_t rows_a,
                      std::size_t inner_k,
                      std::size_t cols_b) noexcept;

// Контрольная скалярная версия: порядок циклов i-k-j (шаг 1), векторизация отключена флагами компилятора.
void matmul_scalar_ikj_fixed(const Scalar* LAB2_RESTRICT a,
                             const Scalar* LAB2_RESTRICT b,
                             Scalar* LAB2_RESTRICT c) noexcept;

void matmul_scalar_ikj_dyn(const Scalar* LAB2_RESTRICT a,
                           const Scalar* LAB2_RESTRICT b,
                           Scalar* LAB2_RESTRICT c,
                           std::size_t rows_a,
                           std::size_t inner_k,
                           std::size_t cols_b) noexcept;

// Способ 2: порядок циклов i-k-j с явно включённой автовекторизацией компилятора.
void matmul_autovec_fixed(const Scalar* LAB2_RESTRICT a,
                          const Scalar* LAB2_RESTRICT b,
                          Scalar* LAB2_RESTRICT c) noexcept;

void matmul_autovec_dyn(const Scalar* LAB2_RESTRICT a,
                        const Scalar* LAB2_RESTRICT b,
                        Scalar* LAB2_RESTRICT c,
                        std::size_t rows_a,
                        std::size_t inner_k,
                        std::size_t cols_b) noexcept;

// Способ 3: ручная SIMD-векторизация (ARM NEON / x86 AVX2 / x86 SSE2 intrinsics), без транспонирования.
void matmul_simd_fixed(const Scalar* LAB2_RESTRICT a,
                       const Scalar* LAB2_RESTRICT b,
                       Scalar* LAB2_RESTRICT c) noexcept;

void matmul_simd_dyn(const Scalar* LAB2_RESTRICT a,
                     const Scalar* LAB2_RESTRICT b,
                     Scalar* LAB2_RESTRICT c,
                     std::size_t rows_a,
                     std::size_t inner_k,
                     std::size_t cols_b) noexcept;

// Описание активного набора SIMD-инструкций в текущей сборке.
const char* active_simd_backend() noexcept;

} // namespace lab2
