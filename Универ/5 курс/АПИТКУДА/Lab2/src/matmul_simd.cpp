#include "matmul.hpp"

#include <cmath>
#include <cstring>

#if defined(__aarch64__) || defined(_M_ARM64)
#include <arm_neon.h>
#define LAB2_BACKEND_NEON 1
#elif defined(__AVX2__)
#include <immintrin.h>
#define LAB2_BACKEND_AVX2 1
#elif defined(__SSE2__) || defined(_M_X64) || (defined(_M_IX86_FP) && _M_IX86_FP >= 2)
#include <emmintrin.h>
#define LAB2_BACKEND_SSE2 1
#endif

namespace lab2 {

namespace {

inline float mul_add_tail(float a, float b, float acc) noexcept {
#if defined(LAB2_USE_FMA)
    return std::fmaf(a, b, acc);
#else
    return acc + a * b;
#endif
}

#if defined(LAB2_BACKEND_NEON)

inline float32x4_t neon_madd(float32x4_t a, float32x4_t b, float32x4_t acc) noexcept {
#if defined(LAB2_USE_FMA)
    return vfmaq_f32(acc, a, b);
#else
    return vaddq_f32(acc, vmulq_f32(a, b));
#endif
}

// Ручная векторизация ARM NEON (128 бит, 4 x float).
// Развёртка по k на 4 строки B и по j на 4 вектора (16 float = 64 Б)
// снижает число чтений/записей строки C в 4 раза при строгом сохранении
// порядка суммирования по k = 0..inner_k-1 (побитовое совпадение со скалярной версией).
inline void matmul_simd_impl(const Scalar* LAB2_RESTRICT a,
                             const Scalar* LAB2_RESTRICT b,
                             Scalar* LAB2_RESTRICT c,
                             std::size_t rows_a,
                             std::size_t inner_k,
                             std::size_t cols_b) noexcept {
    std::memset(c, 0, rows_a * cols_b * sizeof(Scalar));

    for (std::size_t i = 0; i < rows_a; ++i) {
        const Scalar* LAB2_RESTRICT a_row = a + i * inner_k;
        Scalar* LAB2_RESTRICT c_row = c + i * cols_b;

        std::size_t k = 0;
        for (; k + 4 <= inner_k; k += 4) {
            const Scalar s0 = a_row[k + 0];
            const Scalar s1 = a_row[k + 1];
            const Scalar s2 = a_row[k + 2];
            const Scalar s3 = a_row[k + 3];

            const float32x4_t a0 = vdupq_n_f32(s0);
            const float32x4_t a1 = vdupq_n_f32(s1);
            const float32x4_t a2 = vdupq_n_f32(s2);
            const float32x4_t a3 = vdupq_n_f32(s3);

            const Scalar* LAB2_RESTRICT b0 = b + (k + 0) * cols_b;
            const Scalar* LAB2_RESTRICT b1 = b + (k + 1) * cols_b;
            const Scalar* LAB2_RESTRICT b2 = b + (k + 2) * cols_b;
            const Scalar* LAB2_RESTRICT b3 = b + (k + 3) * cols_b;

            std::size_t j = 0;
            for (; j + 16 <= cols_b; j += 16) {
                float32x4_t c0 = vld1q_f32(c_row + j + 0);
                float32x4_t c1 = vld1q_f32(c_row + j + 4);
                float32x4_t c2 = vld1q_f32(c_row + j + 8);
                float32x4_t c3 = vld1q_f32(c_row + j + 12);

                c0 = neon_madd(a0, vld1q_f32(b0 + j + 0), c0);
                c1 = neon_madd(a0, vld1q_f32(b0 + j + 4), c1);
                c2 = neon_madd(a0, vld1q_f32(b0 + j + 8), c2);
                c3 = neon_madd(a0, vld1q_f32(b0 + j + 12), c3);

                c0 = neon_madd(a1, vld1q_f32(b1 + j + 0), c0);
                c1 = neon_madd(a1, vld1q_f32(b1 + j + 4), c1);
                c2 = neon_madd(a1, vld1q_f32(b1 + j + 8), c2);
                c3 = neon_madd(a1, vld1q_f32(b1 + j + 12), c3);

                c0 = neon_madd(a2, vld1q_f32(b2 + j + 0), c0);
                c1 = neon_madd(a2, vld1q_f32(b2 + j + 4), c1);
                c2 = neon_madd(a2, vld1q_f32(b2 + j + 8), c2);
                c3 = neon_madd(a2, vld1q_f32(b2 + j + 12), c3);

                c0 = neon_madd(a3, vld1q_f32(b3 + j + 0), c0);
                c1 = neon_madd(a3, vld1q_f32(b3 + j + 4), c1);
                c2 = neon_madd(a3, vld1q_f32(b3 + j + 8), c2);
                c3 = neon_madd(a3, vld1q_f32(b3 + j + 12), c3);

                vst1q_f32(c_row + j + 0, c0);
                vst1q_f32(c_row + j + 4, c1);
                vst1q_f32(c_row + j + 8, c2);
                vst1q_f32(c_row + j + 12, c3);
            }
            for (; j + 4 <= cols_b; j += 4) {
                float32x4_t cv = vld1q_f32(c_row + j);
                cv = neon_madd(a0, vld1q_f32(b0 + j), cv);
                cv = neon_madd(a1, vld1q_f32(b1 + j), cv);
                cv = neon_madd(a2, vld1q_f32(b2 + j), cv);
                cv = neon_madd(a3, vld1q_f32(b3 + j), cv);
                vst1q_f32(c_row + j, cv);
            }
            for (; j < cols_b; ++j) {
                Scalar cv = c_row[j];
                cv = mul_add_tail(s0, b0[j], cv);
                cv = mul_add_tail(s1, b1[j], cv);
                cv = mul_add_tail(s2, b2[j], cv);
                cv = mul_add_tail(s3, b3[j], cv);
                c_row[j] = cv;
            }
        }

        for (; k < inner_k; ++k) {
            const Scalar s = a_row[k];
            const float32x4_t av = vdupq_n_f32(s);
            const Scalar* LAB2_RESTRICT b_row = b + k * cols_b;
            std::size_t j = 0;
            for (; j + 4 <= cols_b; j += 4) {
                float32x4_t cv = vld1q_f32(c_row + j);
                cv = neon_madd(av, vld1q_f32(b_row + j), cv);
                vst1q_f32(c_row + j, cv);
            }
            for (; j < cols_b; ++j) {
                c_row[j] = mul_add_tail(s, b_row[j], c_row[j]);
            }
        }
    }
}

#elif defined(LAB2_BACKEND_AVX2)

inline __m256 avx2_madd(__m256 a, __m256 b, __m256 acc) noexcept {
#if defined(LAB2_USE_FMA) && defined(__FMA__)
    return _mm256_fmadd_ps(a, b, acc);
#else
    return _mm256_add_ps(acc, _mm256_mul_ps(a, b));
#endif
}

// Ручная векторизация x86 AVX2 (256 бит, 8 x float).
inline void matmul_simd_impl(const Scalar* LAB2_RESTRICT a,
                             const Scalar* LAB2_RESTRICT b,
                             Scalar* LAB2_RESTRICT c,
                             std::size_t rows_a,
                             std::size_t inner_k,
                             std::size_t cols_b) noexcept {
    std::memset(c, 0, rows_a * cols_b * sizeof(Scalar));

    for (std::size_t i = 0; i < rows_a; ++i) {
        const Scalar* LAB2_RESTRICT a_row = a + i * inner_k;
        Scalar* LAB2_RESTRICT c_row = c + i * cols_b;

        std::size_t k = 0;
        for (; k + 4 <= inner_k; k += 4) {
            const Scalar s0 = a_row[k + 0];
            const Scalar s1 = a_row[k + 1];
            const Scalar s2 = a_row[k + 2];
            const Scalar s3 = a_row[k + 3];

            const __m256 a0 = _mm256_set1_ps(s0);
            const __m256 a1 = _mm256_set1_ps(s1);
            const __m256 a2 = _mm256_set1_ps(s2);
            const __m256 a3 = _mm256_set1_ps(s3);

            const Scalar* LAB2_RESTRICT b0 = b + (k + 0) * cols_b;
            const Scalar* LAB2_RESTRICT b1 = b + (k + 1) * cols_b;
            const Scalar* LAB2_RESTRICT b2 = b + (k + 2) * cols_b;
            const Scalar* LAB2_RESTRICT b3 = b + (k + 3) * cols_b;

            std::size_t j = 0;
            for (; j + 16 <= cols_b; j += 16) {
                __m256 c0 = _mm256_loadu_ps(c_row + j + 0);
                __m256 c1 = _mm256_loadu_ps(c_row + j + 8);

                c0 = avx2_madd(a0, _mm256_loadu_ps(b0 + j + 0), c0);
                c1 = avx2_madd(a0, _mm256_loadu_ps(b0 + j + 8), c1);
                c0 = avx2_madd(a1, _mm256_loadu_ps(b1 + j + 0), c0);
                c1 = avx2_madd(a1, _mm256_loadu_ps(b1 + j + 8), c1);
                c0 = avx2_madd(a2, _mm256_loadu_ps(b2 + j + 0), c0);
                c1 = avx2_madd(a2, _mm256_loadu_ps(b2 + j + 8), c1);
                c0 = avx2_madd(a3, _mm256_loadu_ps(b3 + j + 0), c0);
                c1 = avx2_madd(a3, _mm256_loadu_ps(b3 + j + 8), c1);

                _mm256_storeu_ps(c_row + j + 0, c0);
                _mm256_storeu_ps(c_row + j + 8, c1);
            }
            for (; j + 8 <= cols_b; j += 8) {
                __m256 cv = _mm256_loadu_ps(c_row + j);
                cv = avx2_madd(a0, _mm256_loadu_ps(b0 + j), cv);
                cv = avx2_madd(a1, _mm256_loadu_ps(b1 + j), cv);
                cv = avx2_madd(a2, _mm256_loadu_ps(b2 + j), cv);
                cv = avx2_madd(a3, _mm256_loadu_ps(b3 + j), cv);
                _mm256_storeu_ps(c_row + j, cv);
            }
            for (; j < cols_b; ++j) {
                Scalar cv = c_row[j];
                cv = mul_add_tail(s0, b0[j], cv);
                cv = mul_add_tail(s1, b1[j], cv);
                cv = mul_add_tail(s2, b2[j], cv);
                cv = mul_add_tail(s3, b3[j], cv);
                c_row[j] = cv;
            }
        }

        for (; k < inner_k; ++k) {
            const Scalar s = a_row[k];
            const __m256 av = _mm256_set1_ps(s);
            const Scalar* LAB2_RESTRICT b_row = b + k * cols_b;
            std::size_t j = 0;
            for (; j + 8 <= cols_b; j += 8) {
                __m256 cv = _mm256_loadu_ps(c_row + j);
                cv = avx2_madd(av, _mm256_loadu_ps(b_row + j), cv);
                _mm256_storeu_ps(c_row + j, cv);
            }
            for (; j < cols_b; ++j) {
                c_row[j] = mul_add_tail(s, b_row[j], c_row[j]);
            }
        }
    }
}

#elif defined(LAB2_BACKEND_SSE2)

// Ручная векторизация x86 SSE2 (128 бит, 4 x float).
inline void matmul_simd_impl(const Scalar* LAB2_RESTRICT a,
                             const Scalar* LAB2_RESTRICT b,
                             Scalar* LAB2_RESTRICT c,
                             std::size_t rows_a,
                             std::size_t inner_k,
                             std::size_t cols_b) noexcept {
    std::memset(c, 0, rows_a * cols_b * sizeof(Scalar));

    for (std::size_t i = 0; i < rows_a; ++i) {
        const Scalar* LAB2_RESTRICT a_row = a + i * inner_k;
        Scalar* LAB2_RESTRICT c_row = c + i * cols_b;

        std::size_t k = 0;
        for (; k + 4 <= inner_k; k += 4) {
            const Scalar s0 = a_row[k + 0];
            const Scalar s1 = a_row[k + 1];
            const Scalar s2 = a_row[k + 2];
            const Scalar s3 = a_row[k + 3];

            const __m128 a0 = _mm_set1_ps(s0);
            const __m128 a1 = _mm_set1_ps(s1);
            const __m128 a2 = _mm_set1_ps(s2);
            const __m128 a3 = _mm_set1_ps(s3);

            const Scalar* LAB2_RESTRICT b0 = b + (k + 0) * cols_b;
            const Scalar* LAB2_RESTRICT b1 = b + (k + 1) * cols_b;
            const Scalar* LAB2_RESTRICT b2 = b + (k + 2) * cols_b;
            const Scalar* LAB2_RESTRICT b3 = b + (k + 3) * cols_b;

            std::size_t j = 0;
            for (; j + 16 <= cols_b; j += 16) {
                __m128 c0 = _mm_loadu_ps(c_row + j + 0);
                __m128 c1 = _mm_loadu_ps(c_row + j + 4);
                __m128 c2 = _mm_loadu_ps(c_row + j + 8);
                __m128 c3 = _mm_loadu_ps(c_row + j + 12);

                c0 = _mm_add_ps(c0, _mm_mul_ps(a0, _mm_loadu_ps(b0 + j + 0)));
                c1 = _mm_add_ps(c1, _mm_mul_ps(a0, _mm_loadu_ps(b0 + j + 4)));
                c2 = _mm_add_ps(c2, _mm_mul_ps(a0, _mm_loadu_ps(b0 + j + 8)));
                c3 = _mm_add_ps(c3, _mm_mul_ps(a0, _mm_loadu_ps(b0 + j + 12)));

                c0 = _mm_add_ps(c0, _mm_mul_ps(a1, _mm_loadu_ps(b1 + j + 0)));
                c1 = _mm_add_ps(c1, _mm_mul_ps(a1, _mm_loadu_ps(b1 + j + 4)));
                c2 = _mm_add_ps(c2, _mm_mul_ps(a1, _mm_loadu_ps(b1 + j + 8)));
                c3 = _mm_add_ps(c3, _mm_mul_ps(a1, _mm_loadu_ps(b1 + j + 12)));

                c0 = _mm_add_ps(c0, _mm_mul_ps(a2, _mm_loadu_ps(b2 + j + 0)));
                c1 = _mm_add_ps(c1, _mm_mul_ps(a2, _mm_loadu_ps(b2 + j + 4)));
                c2 = _mm_add_ps(c2, _mm_mul_ps(a2, _mm_loadu_ps(b2 + j + 8)));
                c3 = _mm_add_ps(c3, _mm_mul_ps(a2, _mm_loadu_ps(b2 + j + 12)));

                c0 = _mm_add_ps(c0, _mm_mul_ps(a3, _mm_loadu_ps(b3 + j + 0)));
                c1 = _mm_add_ps(c1, _mm_mul_ps(a3, _mm_loadu_ps(b3 + j + 4)));
                c2 = _mm_add_ps(c2, _mm_mul_ps(a3, _mm_loadu_ps(b3 + j + 8)));
                c3 = _mm_add_ps(c3, _mm_mul_ps(a3, _mm_loadu_ps(b3 + j + 12)));

                _mm_storeu_ps(c_row + j + 0, c0);
                _mm_storeu_ps(c_row + j + 4, c1);
                _mm_storeu_ps(c_row + j + 8, c2);
                _mm_storeu_ps(c_row + j + 12, c3);
            }
            for (; j + 4 <= cols_b; j += 4) {
                __m128 cv = _mm_loadu_ps(c_row + j);
                cv = _mm_add_ps(cv, _mm_mul_ps(a0, _mm_loadu_ps(b0 + j)));
                cv = _mm_add_ps(cv, _mm_mul_ps(a1, _mm_loadu_ps(b1 + j)));
                cv = _mm_add_ps(cv, _mm_mul_ps(a2, _mm_loadu_ps(b2 + j)));
                cv = _mm_add_ps(cv, _mm_mul_ps(a3, _mm_loadu_ps(b3 + j)));
                _mm_storeu_ps(c_row + j, cv);
            }
            for (; j < cols_b; ++j) {
                Scalar cv = c_row[j];
                cv = mul_add_tail(s0, b0[j], cv);
                cv = mul_add_tail(s1, b1[j], cv);
                cv = mul_add_tail(s2, b2[j], cv);
                cv = mul_add_tail(s3, b3[j], cv);
                c_row[j] = cv;
            }
        }

        for (; k < inner_k; ++k) {
            const Scalar s = a_row[k];
            const __m128 av = _mm_set1_ps(s);
            const Scalar* LAB2_RESTRICT b_row = b + k * cols_b;
            std::size_t j = 0;
            for (; j + 4 <= cols_b; j += 4) {
                __m128 cv = _mm_loadu_ps(c_row + j);
                cv = _mm_add_ps(cv, _mm_mul_ps(av, _mm_loadu_ps(b_row + j)));
                _mm_storeu_ps(c_row + j, cv);
            }
            for (; j < cols_b; ++j) {
                c_row[j] = mul_add_tail(s, b_row[j], c_row[j]);
            }
        }
    }
}

#else
#error "Не поддерживаемый SIMD-бэкенд: требуется ARM64 NEON, x86 AVX2 или x86 SSE2."
#endif

} // namespace

LAB2_NOINLINE void matmul_simd_fixed(const Scalar* LAB2_RESTRICT a,
                                     const Scalar* LAB2_RESTRICT b,
                                     Scalar* LAB2_RESTRICT c) noexcept {
    matmul_simd_impl(a, b, c, kFixedN, kFixedN, kFixedN);
}

LAB2_NOINLINE void matmul_simd_dyn(const Scalar* LAB2_RESTRICT a,
                                   const Scalar* LAB2_RESTRICT b,
                                   Scalar* LAB2_RESTRICT c,
                                   std::size_t rows_a,
                                   std::size_t inner_k,
                                   std::size_t cols_b) noexcept {
    matmul_simd_impl(a, b, c, rows_a, inner_k, cols_b);
}

const char* active_simd_backend() noexcept {
#if defined(LAB2_BACKEND_NEON)
#if defined(LAB2_USE_FMA)
    return "ARM NEON (128-bit, 4x float, FMA vfmaq_f32)";
#else
    return "ARM NEON (128-bit, 4x float, vmulq_f32 + vaddq_f32)";
#endif
#elif defined(LAB2_BACKEND_AVX2)
#if defined(LAB2_USE_FMA) && defined(__FMA__)
    return "x86 AVX2+FMA (256-bit, 8x float, _mm256_fmadd_ps)";
#else
    return "x86 AVX2 (256-bit, 8x float, _mm256_mul_ps + _mm256_add_ps)";
#endif
#elif defined(LAB2_BACKEND_SSE2)
    return "x86 SSE2 (128-bit, 4x float, _mm_mul_ps + _mm_add_ps)";
#else
    return "unknown";
#endif
}

} // namespace lab2
