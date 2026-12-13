#include "matmul.hpp"
#include <cmath>
#include <cstring>

// Контрольная версия 1б: порядок i-k-j (последовательный обход B и C без транспонирования),
// векторизация принудительно отключена (-fno-vectorize -fno-slp-vectorize).
__attribute__((noinline))
void matmul_scalar_fixed(const float* __restrict__ a, const float* __restrict__ b,
                         float* __restrict__ c) noexcept {
    std::memset(c, 0, MAT_N * MAT_N * sizeof(float));
    for (std::size_t i = 0; i < MAT_N; ++i) {
        const float* __restrict__ a_row = a + i * MAT_N;
        float* __restrict__ c_row = c + i * MAT_N;
        for (std::size_t k = 0; k < MAT_N; ++k) {
            const float a_ik = a_row[k];
            const float* __restrict__ b_row = b + k * MAT_N;
            for (std::size_t j = 0; j < MAT_N; ++j) {
                c_row[j] = std::fmaf(a_ik, b_row[j], c_row[j]);
            }
        }
    }
}

__attribute__((noinline))
void matmul_scalar_dyn(const float* __restrict__ a, const float* __restrict__ b,
                       float* __restrict__ c, std::size_t L, std::size_t M, std::size_t N) noexcept {
    std::memset(c, 0, L * N * sizeof(float));
    for (std::size_t i = 0; i < L; ++i) {
        const float* __restrict__ a_row = a + i * M;
        float* __restrict__ c_row = c + i * N;
        for (std::size_t k = 0; k < M; ++k) {
            const float a_ik = a_row[k];
            const float* __restrict__ b_row = b + k * N;
            for (std::size_t j = 0; j < N; ++j) {
                c_row[j] = std::fmaf(a_ik, b_row[j], c_row[j]);
            }
        }
    }
}
