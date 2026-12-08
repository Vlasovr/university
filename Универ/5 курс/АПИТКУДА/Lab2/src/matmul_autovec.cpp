#include "matmul.hpp"

#include <cmath>
#include <cstring>

namespace lab2 {

namespace {
inline float mul_add_autovec(float a, float b, float acc) noexcept {
#if defined(LAB2_USE_FMA)
    return std::fmaf(a, b, acc);
#else
    return acc + a * b;
#endif
}
} // namespace

// Способ 2: порядок циклов i-k-j (broadcast a_ik, шаг 1 по строкам B и C, без транспонирования).
// Компилируется с явно включённой автовекторизацией (-fvectorize -fslp-vectorize).
LAB2_NOINLINE void matmul_autovec_fixed(const Scalar* LAB2_RESTRICT a,
                                        const Scalar* LAB2_RESTRICT b,
                                        Scalar* LAB2_RESTRICT c) noexcept {
    constexpr std::size_t N = kFixedN;
    std::memset(c, 0, N * N * sizeof(Scalar));

    for (std::size_t i = 0; i < N; ++i) {
        const Scalar* LAB2_RESTRICT a_row = a + i * N;
        Scalar* LAB2_RESTRICT c_row = c + i * N;
        for (std::size_t k = 0; k < N; ++k) {
            const Scalar a_ik = a_row[k];
            const Scalar* LAB2_RESTRICT b_row = b + k * N;
            for (std::size_t j = 0; j < N; ++j) {
                c_row[j] = mul_add_autovec(a_ik, b_row[j], c_row[j]);
            }
        }
    }
}

LAB2_NOINLINE void matmul_autovec_dyn(const Scalar* LAB2_RESTRICT a,
                                      const Scalar* LAB2_RESTRICT b,
                                      Scalar* LAB2_RESTRICT c,
                                      std::size_t rows_a,
                                      std::size_t inner_k,
                                      std::size_t cols_b) noexcept {
    std::memset(c, 0, rows_a * cols_b * sizeof(Scalar));

    for (std::size_t i = 0; i < rows_a; ++i) {
        const Scalar* LAB2_RESTRICT a_row = a + i * inner_k;
        Scalar* LAB2_RESTRICT c_row = c + i * cols_b;
        for (std::size_t k = 0; k < inner_k; ++k) {
            const Scalar a_ik = a_row[k];
            const Scalar* LAB2_RESTRICT b_row = b + k * cols_b;
            for (std::size_t j = 0; j < cols_b; ++j) {
                c_row[j] = mul_add_autovec(a_ik, b_row[j], c_row[j]);
            }
        }
    }
}

} // namespace lab2
