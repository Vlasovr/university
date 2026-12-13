#include "matmul.hpp"
#include <arm_neon.h>
#include <cmath>
#include <cstring>

// Способ 3: ручная SIMD-векторизация ARM NEON (128 бит, 4 x float).
// Развёртка 4 строки B x 4 вектора C (16 float) сокращает трафик чтения/записи C в 4 раза
// при сохранении строгого порядка накопления по k (побитовое совпадение с эталоном).
static void matmul_neon_impl(const float* __restrict__ a, const float* __restrict__ b,
                             float* __restrict__ c, std::size_t L, std::size_t M, std::size_t N) noexcept {
    std::memset(c, 0, L * N * sizeof(float));

    for (std::size_t i = 0; i < L; ++i) {
        const float* __restrict__ a_row = a + i * M;
        float* __restrict__ c_row = c + i * N;

        std::size_t k = 0;
        for (; k + 4 <= M; k += 4) {
            const float s0 = a_row[k + 0], s1 = a_row[k + 1];
            const float s2 = a_row[k + 2], s3 = a_row[k + 3];
            const float32x4_t a0 = vdupq_n_f32(s0), a1 = vdupq_n_f32(s1);
            const float32x4_t a2 = vdupq_n_f32(s2), a3 = vdupq_n_f32(s3);

            const float* __restrict__ b0 = b + (k + 0) * N;
            const float* __restrict__ b1 = b + (k + 1) * N;
            const float* __restrict__ b2 = b + (k + 2) * N;
            const float* __restrict__ b3 = b + (k + 3) * N;

            std::size_t j = 0;
            for (; j + 16 <= N; j += 16) {
                float32x4_t c0 = vld1q_f32(c_row + j + 0);
                float32x4_t c1 = vld1q_f32(c_row + j + 4);
                float32x4_t c2 = vld1q_f32(c_row + j + 8);
                float32x4_t c3 = vld1q_f32(c_row + j + 12);

                c0 = vfmaq_f32(c0, a0, vld1q_f32(b0 + j + 0));
                c1 = vfmaq_f32(c1, a0, vld1q_f32(b0 + j + 4));
                c2 = vfmaq_f32(c2, a0, vld1q_f32(b0 + j + 8));
                c3 = vfmaq_f32(c3, a0, vld1q_f32(b0 + j + 12));

                c0 = vfmaq_f32(c0, a1, vld1q_f32(b1 + j + 0));
                c1 = vfmaq_f32(c1, a1, vld1q_f32(b1 + j + 4));
                c2 = vfmaq_f32(c2, a1, vld1q_f32(b1 + j + 8));
                c3 = vfmaq_f32(c3, a1, vld1q_f32(b1 + j + 12));

                c0 = vfmaq_f32(c0, a2, vld1q_f32(b2 + j + 0));
                c1 = vfmaq_f32(c1, a2, vld1q_f32(b2 + j + 4));
                c2 = vfmaq_f32(c2, a2, vld1q_f32(b2 + j + 8));
                c3 = vfmaq_f32(c3, a2, vld1q_f32(b2 + j + 12));

                c0 = vfmaq_f32(c0, a3, vld1q_f32(b3 + j + 0));
                c1 = vfmaq_f32(c1, a3, vld1q_f32(b3 + j + 4));
                c2 = vfmaq_f32(c2, a3, vld1q_f32(b3 + j + 8));
                c3 = vfmaq_f32(c3, a3, vld1q_f32(b3 + j + 12));

                vst1q_f32(c_row + j + 0,  c0);
                vst1q_f32(c_row + j + 4,  c1);
                vst1q_f32(c_row + j + 8,  c2);
                vst1q_f32(c_row + j + 12, c3);
            }
            for (; j + 4 <= N; j += 4) {
                float32x4_t cv = vld1q_f32(c_row + j);
                cv = vfmaq_f32(cv, a0, vld1q_f32(b0 + j));
                cv = vfmaq_f32(cv, a1, vld1q_f32(b1 + j));
                cv = vfmaq_f32(cv, a2, vld1q_f32(b2 + j));
                cv = vfmaq_f32(cv, a3, vld1q_f32(b3 + j));
                vst1q_f32(c_row + j, cv);
            }
            for (; j < N; ++j) {
                float cv = c_row[j];
                cv = std::fmaf(s0, b0[j], cv);
                cv = std::fmaf(s1, b1[j], cv);
                cv = std::fmaf(s2, b2[j], cv);
                cv = std::fmaf(s3, b3[j], cv);
                c_row[j] = cv;
            }
        }

        for (; k < M; ++k) {
            const float s = a_row[k];
            const float32x4_t av = vdupq_n_f32(s);
            const float* __restrict__ b_row = b + k * N;
            std::size_t j = 0;
            for (; j + 4 <= N; j += 4) {
                float32x4_t cv = vld1q_f32(c_row + j);
                cv = vfmaq_f32(cv, av, vld1q_f32(b_row + j));
                vst1q_f32(c_row + j, cv);
            }
            for (; j < N; ++j) {
                c_row[j] = std::fmaf(s, b_row[j], c_row[j]);
            }
        }
    }
}

__attribute__((noinline))
void matmul_neon_fixed(const float* __restrict__ a, const float* __restrict__ b,
                       float* __restrict__ c) noexcept {
    matmul_neon_impl(a, b, c, MAT_N, MAT_N, MAT_N);
}

__attribute__((noinline))
void matmul_neon_dyn(const float* __restrict__ a, const float* __restrict__ b,
                     float* __restrict__ c, std::size_t L, std::size_t M, std::size_t N) noexcept {
    matmul_neon_impl(a, b, c, L, M, N);
}
