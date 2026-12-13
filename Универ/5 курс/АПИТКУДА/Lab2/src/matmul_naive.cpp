#include "matmul.hpp"
#include <cmath>

// Способ 1: умножение «в лоб» (строка * столбец, порядок i-j-k).
// Компилируется с -fno-vectorize -fno-slp-vectorize.
__attribute__((noinline))
void matmul_naive_fixed(const float* __restrict__ a, const float* __restrict__ b,
                        float* __restrict__ c) noexcept {
    for (std::size_t i = 0; i < MAT_N; ++i) {
        const float* __restrict__ a_row = a + i * MAT_N;
        float* __restrict__ c_row = c + i * MAT_N;
        for (std::size_t j = 0; j < MAT_N; ++j) {
            float sum = 0.0f;
            for (std::size_t k = 0; k < MAT_N; ++k) {
                sum = std::fmaf(a_row[k], b[k * MAT_N + j], sum);
            }
            c_row[j] = sum;
        }
    }
}

__attribute__((noinline))
void matmul_naive_dyn(const float* __restrict__ a, const float* __restrict__ b,
                      float* __restrict__ c, std::size_t L, std::size_t M, std::size_t N) noexcept {
    for (std::size_t i = 0; i < L; ++i) {
        const float* __restrict__ a_row = a + i * M;
        float* __restrict__ c_row = c + i * N;
        for (std::size_t j = 0; j < N; ++j) {
            float sum = 0.0f;
            for (std::size_t k = 0; k < M; ++k) {
                sum = std::fmaf(a_row[k], b[k * N + j], sum);
            }
            c_row[j] = sum;
        }
    }
}
