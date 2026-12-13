#pragma once

#include <cstddef>

// Вариант гр. 250541 (№ 4 из 13, первая половина списка): тип float.
constexpr std::size_t MAT_N = 1536;

// Способ 1: классический i-j-k (без векторизации).
void matmul_naive_fixed(const float* __restrict__ a, const float* __restrict__ b,
                        float* __restrict__ c) noexcept;
void matmul_naive_dyn(const float* __restrict__ a, const float* __restrict__ b,
                      float* __restrict__ c, std::size_t L, std::size_t M, std::size_t N) noexcept;

// Способ 1б (контроль): i-k-j (шаг 1 по памяти, без векторизации).
void matmul_scalar_fixed(const float* __restrict__ a, const float* __restrict__ b,
                         float* __restrict__ c) noexcept;
void matmul_scalar_dyn(const float* __restrict__ a, const float* __restrict__ b,
                       float* __restrict__ c, std::size_t L, std::size_t M, std::size_t N) noexcept;

// Способ 2: i-k-j с автовекторизацией компилятора (-fvectorize).
void matmul_autovec_fixed(const float* __restrict__ a, const float* __restrict__ b,
                          float* __restrict__ c) noexcept;
void matmul_autovec_dyn(const float* __restrict__ a, const float* __restrict__ b,
                        float* __restrict__ c, std::size_t L, std::size_t M, std::size_t N) noexcept;

// Способ 3: ручная SIMD-векторизация ARM NEON (<arm_neon.h>).
void matmul_neon_fixed(const float* __restrict__ a, const float* __restrict__ b,
                       float* __restrict__ c) noexcept;
void matmul_neon_dyn(const float* __restrict__ a, const float* __restrict__ b,
                     float* __restrict__ c, std::size_t L, std::size_t M, std::size_t N) noexcept;
