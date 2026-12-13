#include "matmul.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <iomanip>
#include <iostream>
#include <random>
#include <string>
#include <vector>

#include <pthread/qos.h>
#include <sys/sysctl.h>

static std::string cpu_brand() {
    std::size_t sz = 0;
    if (sysctlbyname("machdep.cpu.brand_string", nullptr, &sz, nullptr, 0) != 0 || sz == 0)
        return "Apple Silicon";
    std::string s(sz, '\0');
    sysctlbyname("machdep.cpu.brand_string", s.data(), &sz, nullptr, 0);
    while (!s.empty() && s.back() == '\0') s.pop_back();
    return s;
}

static float* alloc_mat(std::size_t rows, std::size_t cols) {
    void* raw = nullptr;
    if (posix_memalign(&raw, 128, rows * cols * sizeof(float)) != 0 || !raw) {
        std::cerr << "Ошибка выделения памяти\n";
        std::exit(1);
    }
    return static_cast<float*>(raw);
}

static void fill_random(float* data, std::size_t count, std::uint32_t seed) {
    std::mt19937 rng(seed);
    std::uniform_real_distribution<float> dist(-1.0f, 1.0f);
    for (std::size_t i = 0; i < count; ++i) data[i] = dist(rng);
}

static std::size_t count_bit_diff(const float* ref, const float* cand, std::size_t n, double& max_diff) {
    max_diff = 0.0;
    std::size_t diff_cnt = 0;
    for (std::size_t i = 0; i < n; ++i) {
        std::uint32_t b1 = 0, b2 = 0;
        std::memcpy(&b1, ref + i, sizeof(b1));
        std::memcpy(&b2, cand + i, sizeof(b2));
        if (b1 != b2) ++diff_cnt;
        const double d = std::abs(static_cast<double>(ref[i]) - static_cast<double>(cand[i]));
        if (d > max_diff) max_diff = d;
    }
    return diff_cnt;
}

static volatile double g_sink = 0.0;

template <typename Fn>
static std::pair<double, double> measure_runs(Fn fn, const float* dst, std::size_t count, int runs) {
    using Clock = std::chrono::high_resolution_clock;
    fn(); // прогрев
    g_sink = dst[0];

    std::vector<double> t(runs);
    for (int r = 0; r < runs; ++r) {
        const auto t0 = Clock::now();
        fn();
        const auto t1 = Clock::now();
        g_sink = dst[r % count];
        t[r] = std::chrono::duration<double>(t1 - t0).count();
    }
    std::sort(t.begin(), t.end());
    return {t[runs / 2], t[0]}; // медиана, минимум (в секундах)
}

static void run_square(std::size_t n, bool fixed, int runs) {
    const std::size_t count = n * n;
    const double flops = 2.0 * n * n * n;

    float* a = alloc_mat(n, n);
    float* b = alloc_mat(n, n);
    float* c1 = alloc_mat(n, n);
    float* c2 = alloc_mat(n, n);
    float* c3 = alloc_mat(n, n);
    float* c4 = alloc_mat(n, n);
    fill_random(a, count, 250541u);
    fill_random(b, count, 202604u);

    auto m1 = measure_runs([&] { fixed ? matmul_naive_fixed(a, b, c1)   : matmul_naive_dyn(a, b, c1, n, n, n);   }, c1, count, runs);
    auto m2 = measure_runs([&] { fixed ? matmul_scalar_fixed(a, b, c2)  : matmul_scalar_dyn(a, b, c2, n, n, n);  }, c2, count, runs);
    auto m3 = measure_runs([&] { fixed ? matmul_autovec_fixed(a, b, c3) : matmul_autovec_dyn(a, b, c3, n, n, n); }, c3, count, runs);
    auto m4 = measure_runs([&] { fixed ? matmul_neon_fixed(a, b, c4)    : matmul_neon_dyn(a, b, c4, n, n, n);    }, c4, count, runs);

    struct Row { const char* name; std::pair<double, double> tm; const float* ptr; };
    const Row rows[4] = {
        {"1. Naive i-j-k (no-vec)",   m1, c1},
        {"1b. Scalar i-k-j (no-vec)", m2, c2},
        {"2. Auto-vec i-k-j",         m3, c3},
        {"3. Manual SIMD (NEON)",     m4, c4},
    };

    std::cout << "\n=== Размер: " << n << " x " << n << (fixed ? " (fixed)" : " (dyn)")
              << " | 3 матрицы: " << std::fixed << std::setprecision(2)
              << (3.0 * count * sizeof(float) / (1024.0 * 1024.0)) << " МБ | R=" << runs << " ===\n";
    std::cout << std::left << std::setw(28) << "Метод"
              << std::right << std::setw(9) << "Med, s" << std::setw(9) << "Min, s"
              << std::setw(10) << "GFLOP/s" << std::setw(10) << "x(naive)"
              << std::setw(11) << "x(scalar)" << std::setw(10) << "BitDiff"
              << "\n" << std::string(87, '-') << "\n";

    bool ok = true;
    for (const auto& r : rows) {
        double max_diff = 0.0;
        const std::size_t bdiff = count_bit_diff(c1, r.ptr, count, max_diff);
        if (bdiff != 0 || max_diff > 1e-4) ok = false;
        const double gflops = flops / (r.tm.first * 1e9);
        std::cout << std::left << std::setw(28) << r.name
                  << std::right << std::fixed << std::setprecision(4)
                  << std::setw(9) << r.tm.first << std::setw(9) << r.tm.second
                  << std::setprecision(2) << std::setw(10) << gflops
                  << std::setw(9) << (m1.first / r.tm.first) << "x"
                  << std::setw(10) << (m2.first / r.tm.first) << "x"
                  << std::setw(10) << bdiff << "\n";
    }
    std::cout << "Побитовая проверка всех " << count << " элементов: " << (ok ? "OK" : "FAIL") << "\n";

    std::free(a); std::free(b); std::free(c1); std::free(c2); std::free(c3); std::free(c4);
    if (!ok) std::exit(1);
}

static void verify_rect() {
    constexpr std::size_t L = 333, M = 277, N = 419;
    float* a = alloc_mat(L, M); float* b = alloc_mat(M, N);
    float* c1 = alloc_mat(L, N); float* c2 = alloc_mat(L, N);
    float* c3 = alloc_mat(L, N); float* c4 = alloc_mat(L, N);
    fill_random(a, L * M, 101u); fill_random(b, M * N, 202u);

    matmul_naive_dyn(a, b, c1, L, M, N);
    matmul_scalar_dyn(a, b, c2, L, M, N);
    matmul_autovec_dyn(a, b, c3, L, M, N);
    matmul_neon_dyn(a, b, c4, L, M, N);

    double d2 = 0, d3 = 0, d4 = 0;
    const auto b2 = count_bit_diff(c1, c2, L * N, d2);
    const auto b3 = count_bit_diff(c1, c3, L * N, d3);
    const auto b4 = count_bit_diff(c1, c4, L * N, d4);
    std::cout << "\nПроверка некратной матрицы 333x277x419: BitDiff = "
              << b2 << " / " << b3 << " / " << b4 << "\n";

    std::free(a); std::free(b); std::free(c1); std::free(c2); std::free(c3); std::free(c4);
    if (b2 || b3 || b4) std::exit(1);
}

int main(int argc, char** argv) {
    pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE, 0);
    std::cout << "CPU: " << cpu_brand() << " | float | ARM NEON (vfmaq_f32) | MAT_N=" << MAT_N << "\n";

    const std::string mode = (argc > 1) ? argv[1] : "fixed";
    if (mode == "all") {
        run_square(512,  false, 3);
        run_square(1024, false, 3);
        run_square(1280, false, 3);
    }
    run_square(MAT_N, true, 3);
    verify_rect();
    return 0;
}
