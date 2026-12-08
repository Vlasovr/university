#include "matmul.hpp"

#include <cmath>

namespace lab2 {

namespace {
inline float mul_add_scalar(float a, float b, float acc) noexcept {
#if defined(LAB2_USE_FMA)
    return std::fmaf(a, b, acc);
#else
    return acc + a * b;
#endif
}
} // namespace

// Способ 1: математическое определение C[i][j] = sum_k A[i][k] * B[k][j] (строка * столбец).
// Компилируется с отключённой автовекторизацией (-fno-vectorize -fno-slp-vectorize).
LAB2_NOINLINE void matmul_naive_fixed(const Scalar* LAB2_RESTRICT a,
                                      const Scalar* LAB2_RESTRICT b,
                                      Scalar* LAB2_RESTRICT c) noexcept {
    constexpr std::size_t N = kFixedN;
    for (std::size_t i = 0; i < N; ++i) {
        const Scalar* LAB2_RESTRICT a_row = a + i * N;
        Scalar* LAB2_RESTRICT c_row = c + i * N;
        for (std::size_t j = 0; j < N; ++j) {
            Scalar sum = 0.0f;
#if defined(_MSC_VER) && defined(LAB2_DISABLE_AUTOVEC)
#pragma loop(no_vector)
#endif
            for (std::size_t k = 0; k < N; ++k) {
                sum = mul_add_scalar(a_row[k], b[k * N + j], sum);
            }
            c_row[j] = sum;
        }
    }
}

LAB2_NOINLINE void matmul_naive_dyn(const Scalar* LAB2_RESTRICT a,
                                    const Scalar* LAB2_RESTRICT b,
                                    Scalar* LAB2_RESTRICT c,
                                    std::size_t rows_a,
                                    std::size_t inner_k,
                                    std::size_t cols_b) noexcept {
    for (std::size_t i = 0; i < rows_a; ++i) {
        const Scalar* LAB2_RESTRICT a_row = a + i * inner_k;
        Scalar* LAB2_RESTRICT c_row = c + i * cols_b;
        for (std::size_t j = 0; j < cols_b; ++j) {
            Scalar sum = 0.0f;
#if defined(_MSC_VER) && defined(LAB2_DISABLE_AUTOVEC)
#pragma loop(no_vector)
#endif
            for (std::size_t k = 0; k < inner_k; ++k) {
                sum = mul_add_scalar(a_row[k], b[k * cols_b + j], sum);
            }
            c_row[j] = sum;
        }
    }
}

} // namespace lab2
