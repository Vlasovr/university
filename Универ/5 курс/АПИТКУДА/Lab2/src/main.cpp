#include "matmul.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <functional>
#include <iomanip>
#include <iostream>
#include <limits>
#include <memory>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

#if defined(__APPLE__)
#include <pthread/qos.h>
#include <sys/sysctl.h>
#elif defined(_WIN32)
#include <intrin.h>
#include <malloc.h>
#endif

namespace {

struct AlignedDeleter {
    void operator()(lab2::Scalar* ptr) const noexcept {
        if (!ptr) return;
#if defined(_WIN32)
        _aligned_free(ptr);
#else
        std::free(ptr);
#endif
    }
};

using AlignedFloatBuf = std::unique_ptr<lab2::Scalar[], AlignedDeleter>;

AlignedFloatBuf allocate_matrix(std::size_t rows, std::size_t cols) {
    if (rows == 0 || cols == 0) {
        throw std::runtime_error("Размеры матрицы должны быть строго положительными.");
    }
    if (rows > std::numeric_limits<std::size_t>::max() / cols) {
        throw std::runtime_error("Переполнение при вычислении числа элементов матрицы.");
    }
    const std::size_t elems = rows * cols;
    if (elems > std::numeric_limits<std::size_t>::max() / sizeof(lab2::Scalar)) {
        throw std::runtime_error("Переполнение при вычислении размера матрицы в байтах.");
    }
    const std::size_t bytes = elems * sizeof(lab2::Scalar);

    void* raw = nullptr;
#if defined(_WIN32)
    raw = _aligned_malloc(bytes, lab2::kMatrixAlign);
    if (!raw) {
        throw std::runtime_error("Не удалось выделить память для матрицы.");
    }
#else
    if (posix_memalign(&raw, lab2::kMatrixAlign, bytes) != 0 || !raw) {
        throw std::runtime_error("Не удалось выделить память для матрицы.");
    }
#endif
    return AlignedFloatBuf(static_cast<lab2::Scalar*>(raw));
}

void fill_deterministic(lab2::Scalar* data, std::size_t count, std::uint32_t seed) {
    std::mt19937 rng(seed);
    std::uniform_real_distribution<lab2::Scalar> dist(-1.0f, 1.0f);
    for (std::size_t i = 0; i < count; ++i) {
        data[i] = dist(rng);
    }
}

struct CompareResult {
    std::size_t total_elems = 0;
    std::size_t bit_mismatches = 0;
    std::size_t tol_mismatches = 0;
    double max_abs_diff = 0.0;
    double max_rel_diff = 0.0;
    bool bit_exact = false;
};

CompareResult compare_matrices(const lab2::Scalar* ref,
                               const lab2::Scalar* cand,
                               std::size_t count,
                               double abs_tol = 1e-4) {
    CompareResult res;
    res.total_elems = count;
    for (std::size_t i = 0; i < count; ++i) {
        std::uint32_t b_ref = 0, b_cand = 0;
        std::memcpy(&b_ref, ref + i, sizeof(b_ref));
        std::memcpy(&b_cand, cand + i, sizeof(b_cand));
        if (b_ref != b_cand) {
            ++res.bit_mismatches;
        }
        const double diff = std::abs(static_cast<double>(ref[i]) - static_cast<double>(cand[i]));
        if (diff > res.max_abs_diff) {
            res.max_abs_diff = diff;
        }
        const double denom = std::max(std::abs(static_cast<double>(ref[i])), 1e-12);
        const double rel = diff / denom;
        if (rel > res.max_rel_diff) {
            res.max_rel_diff = rel;
        }
        if (diff > abs_tol || std::isnan(cand[i]) || std::isinf(cand[i])) {
            ++res.tol_mismatches;
        }
    }
    res.bit_exact = (std::memcmp(ref, cand, count * sizeof(lab2::Scalar)) == 0);
    return res;
}

std::uint64_t read_hw_counter() noexcept {
#if defined(__aarch64__)
    std::uint64_t v = 0;
    asm volatile("mrs %0, cntvct_el0" : "=r"(v));
    return v;
#elif defined(__x86_64__) && (defined(__GNUC__) || defined(__clang__))
    std::uint32_t lo = 0, hi = 0;
    asm volatile("rdtsc" : "=a"(lo), "=d"(hi));
    return (static_cast<std::uint64_t>(hi) << 32) | lo;
#elif defined(_MSC_VER) && (defined(_M_X64) || defined(_M_IX86))
    return __rdtsc();
#else
    return 0;
#endif
}

double compute_median(std::vector<double> vals) {
    std::sort(vals.begin(), vals.end());
    const std::size_t n = vals.size();
    return (n % 2 == 1) ? vals[n / 2] : 0.5 * (vals[n / 2 - 1] + vals[n / 2]);
}

std::string query_cpu_brand() {
#if defined(__APPLE__)
    std::size_t sz = 0;
    if (sysctlbyname("machdep.cpu.brand_string", nullptr, &sz, nullptr, 0) == 0 && sz > 0) {
        std::string s(sz, '\0');
        if (sysctlbyname("machdep.cpu.brand_string", s.data(), &sz, nullptr, 0) == 0) {
            while (!s.empty() && s.back() == '\0') s.pop_back();
            return s;
        }
    }
#endif
    return "Generic CPU";
}

struct MethodRow {
    std::string id;
    std::string title;
    double median_s = 0.0;
    double min_s = 0.0;
    double mean_s = 0.0;
    double gflops = 0.0;
    std::uint64_t median_ticks = 0;
    double speedup_vs_naive = 1.0;
    double speedup_vs_scalar = 1.0;
    CompareResult cmp;
};

void print_usage(const char* prog) {
    std::cout
        << "Использование: " << prog << " [опции]\n"
        << "  --runs <R>          Число прогонов каждой версии (по умолчанию: 3)\n"
        << "  --sizes <n1,n2,...> Дополнительная серия размеров N (через запятую)\n"
        << "  --csv <путь>        Путь к CSV-файлу для сохранения результатов\n"
        << "  --verify-rect       Дополнительная проверка прямоугольной некратной матрицы (333x277x419)\n"
        << "  --skip-naive        Пропустить медленный i-j-k при отладочном прогоне больших размеров\n"
        << "  --help              Справка\n";
}

std::vector<std::size_t> parse_sizes(const std::string& raw) {
    std::vector<std::size_t> out;
    std::size_t start = 0;
    while (start < raw.size()) {
        const std::size_t comma = raw.find(',', start);
        const std::string token =
            (comma == std::string::npos) ? raw.substr(start) : raw.substr(start, comma - start);
        if (token.empty()) {
            throw std::runtime_error("Пустой размер в --sizes: " + raw);
        }
        std::size_t pos = 0;
        const auto val = std::stoull(token, &pos, 10);
        if (pos != token.size() || val == 0) {
            throw std::runtime_error("Некорректный размер матрицы: " + token);
        }
        out.push_back(static_cast<std::size_t>(val));
        if (comma == std::string::npos) break;
        start = comma + 1;
    }
    return out;
}

double matrix_element_sum(const lab2::Scalar* data, std::size_t n) noexcept {
    double s = 0.0;
    for (std::size_t i = 0; i < n; ++i) {
        s += static_cast<double>(data[i]);
    }
    return s;
}

volatile double g_sink = 0.0;

std::vector<MethodRow> benchmark_square(std::size_t n,
                                        bool fixed_mode,
                                        std::size_t runs,
                                        bool skip_naive) {
    const std::size_t count = n * n;
    const double flops = 2.0 * static_cast<double>(n) * static_cast<double>(n) * static_cast<double>(n);

    auto a = allocate_matrix(n, n);
    auto b = allocate_matrix(n, n);
    auto c_naive = allocate_matrix(n, n);
    auto c_scalar = allocate_matrix(n, n);
    auto c_autovec = allocate_matrix(n, n);
    auto c_simd = allocate_matrix(n, n);

    fill_deterministic(a.get(), count, 250541u);
    fill_deterministic(b.get(), count, 202604u);

    using Clock = std::chrono::high_resolution_clock;

    auto measure = [&](const std::string& id,
                       const std::string& title,
                       lab2::Scalar* dst,
                       const std::function<void()>& fn) -> MethodRow {
        // Короткий прогрев для стабилизации частоты P-ядра и страниц памяти.
        fn();
        g_sink = static_cast<double>(dst[0]) + static_cast<double>(dst[count - 1]);

        std::vector<double> times_s;
        std::vector<double> ticks_d;
        times_s.reserve(runs);
        ticks_d.reserve(runs);
        for (std::size_t r = 0; r < runs; ++r) {
            const auto t0 = Clock::now();
            const auto tk0 = read_hw_counter();
            fn();
            const auto tk1 = read_hw_counter();
            const auto t1 = Clock::now();

            g_sink = static_cast<double>(dst[r % count]);
            times_s.push_back(std::chrono::duration<double>(t1 - t0).count());
            ticks_d.push_back(static_cast<double>(tk1 - tk0));
        }

        MethodRow row;
        row.id = id;
        row.title = title;
        row.median_s = compute_median(times_s);
        row.min_s = *std::min_element(times_s.begin(), times_s.end());
        row.mean_s = std::accumulate(times_s.begin(), times_s.end(), 0.0) /
                     static_cast<double>(times_s.size());
        row.gflops = (row.median_s > 0.0) ? (flops / (row.median_s * 1.0e9)) : 0.0;
        row.median_ticks = static_cast<std::uint64_t>(compute_median(ticks_d));
        return row;
    };

    std::vector<MethodRow> rows;

    if (!skip_naive) {
        rows.push_back(measure(
            "naive_ijk",
            "1. Naive i-j-k (no-vec)",
            c_naive.get(),
            [&]() {
                if (fixed_mode) {
                    lab2::matmul_naive_fixed(a.get(), b.get(), c_naive.get());
                } else {
                    lab2::matmul_naive_dyn(a.get(), b.get(), c_naive.get(), n, n, n);
                }
            }));
    }

    rows.push_back(measure(
        "scalar_ikj",
        "1b. Scalar i-k-j (no-vec)",
        c_scalar.get(),
        [&]() {
            if (fixed_mode) {
                lab2::matmul_scalar_ikj_fixed(a.get(), b.get(), c_scalar.get());
            } else {
                lab2::matmul_scalar_ikj_dyn(a.get(), b.get(), c_scalar.get(), n, n, n);
            }
        }));

    rows.push_back(measure(
        "autovec_ikj",
        "2. Auto-vec i-k-j (-fvectorize)",
        c_autovec.get(),
        [&]() {
            if (fixed_mode) {
                lab2::matmul_autovec_fixed(a.get(), b.get(), c_autovec.get());
            } else {
                lab2::matmul_autovec_dyn(a.get(), b.get(), c_autovec.get(), n, n, n);
            }
        }));

    rows.push_back(measure(
        "simd_manual",
        "3. Manual SIMD (intrinsics)",
        c_simd.get(),
        [&]() {
            if (fixed_mode) {
                lab2::matmul_simd_fixed(a.get(), b.get(), c_simd.get());
            } else {
                lab2::matmul_simd_dyn(a.get(), b.get(), c_simd.get(), n, n, n);
            }
        }));

    const lab2::Scalar* ref = skip_naive ? c_scalar.get() : c_naive.get();
    const double t_naive = rows[0].median_s;
    const double t_scalar = skip_naive ? rows[0].median_s : rows[1].median_s;

    bool all_ok = true;
    for (auto& r : rows) {
        const lab2::Scalar* ptr =
            (r.id == "naive_ijk") ? c_naive.get() :
            (r.id == "scalar_ikj") ? c_scalar.get() :
            (r.id == "autovec_ikj") ? c_autovec.get() : c_simd.get();
        r.cmp = compare_matrices(ref, ptr, count);
        r.speedup_vs_naive = (r.median_s > 0.0) ? (t_naive / r.median_s) : 0.0;
        r.speedup_vs_scalar = (r.median_s > 0.0) ? (t_scalar / r.median_s) : 0.0;
        if (r.cmp.tol_mismatches > 0) {
            all_ok = false;
        }
    }

    const double ref_sum = matrix_element_sum(ref, count);

    std::cout << "\n--- Размер матриц: " << n << " x " << n
              << (fixed_mode ? " (compile-time kFixedN)" : " (runtime dynamic)")
              << " | 1 матрица: " << std::fixed << std::setprecision(2)
              << (static_cast<double>(count * sizeof(lab2::Scalar)) / (1024.0 * 1024.0)) << " MiB"
              << " | 3 матрицы: "
              << (static_cast<double>(3 * count * sizeof(lab2::Scalar)) / (1024.0 * 1024.0)) << " MiB"
              << " | Повторов: " << runs << " ---\n\n";

    std::cout << std::left << std::setw(38) << "Метод"
              << std::right << std::setw(10) << "Med, s"
              << std::setw(10) << "Min, s"
              << std::setw(10) << "GFLOP/s"
              << std::setw(11) << "x(naive)"
              << std::setw(11) << "x(scalar)"
              << std::setw(13) << "MaxAbsDiff"
              << std::setw(10) << "BitDiff"
              << "\n"
              << std::string(108, '-') << "\n";

    for (const auto& r : rows) {
        std::cout << std::left << std::setw(33) << r.title
                  << std::right << std::fixed << std::setprecision(4) << std::setw(10) << r.median_s
                  << std::setw(10) << r.min_s
                  << std::setprecision(2) << std::setw(10) << r.gflops
                  << std::setw(10) << r.speedup_vs_naive << "x"
                  << std::setw(10) << r.speedup_vs_scalar << "x"
                  << std::scientific << std::setprecision(2) << std::setw(13) << r.cmp.max_abs_diff
                  << std::fixed << std::setw(10) << r.cmp.bit_mismatches
                  << "\n";
    }
    std::cout << "Проверка полного совпадения матриц (фрагменты матриц не выводятся): "
              << (all_ok ? "OK" : "FAIL")
              << " | Контрольная сумма эталона: " << std::fixed << std::setprecision(4) << ref_sum << "\n";

    if (!all_ok) {
        throw std::runtime_error("Обнаружено расхождение результатов перемножения матриц!");
    }
    return rows;
}

void verify_rectangular_case() {
    constexpr std::size_t L = 333, M = 277, N = 419;
    auto a = allocate_matrix(L, M);
    auto b = allocate_matrix(M, N);
    auto c1 = allocate_matrix(L, N);
    auto c2 = allocate_matrix(L, N);
    auto c3 = allocate_matrix(L, N);
    auto c4 = allocate_matrix(L, N);

    fill_deterministic(a.get(), L * M, 101u);
    fill_deterministic(b.get(), M * N, 202u);

    lab2::matmul_naive_dyn(a.get(), b.get(), c1.get(), L, M, N);
    lab2::matmul_scalar_ikj_dyn(a.get(), b.get(), c2.get(), L, M, N);
    lab2::matmul_autovec_dyn(a.get(), b.get(), c3.get(), L, M, N);
    lab2::matmul_simd_dyn(a.get(), b.get(), c4.get(), L, M, N);

    const auto r2 = compare_matrices(c1.get(), c2.get(), L * N);
    const auto r3 = compare_matrices(c1.get(), c3.get(), L * N);
    const auto r4 = compare_matrices(c1.get(), c4.get(), L * N);

    std::cout << "\n--- Бонусная проверка произвольного некратного размера ("
              << L << " x " << M << ") * (" << M << " x " << N << ") ---\n"
              << "  scalar_ikj  vs naive: max_abs_diff=" << std::scientific << r2.max_abs_diff
              << ", bit_diff=" << r2.bit_mismatches << "\n"
              << "  autovec_ikj vs naive: max_abs_diff=" << r3.max_abs_diff
              << ", bit_diff=" << r3.bit_mismatches << "\n"
              << "  simd_manual vs naive: max_abs_diff=" << r4.max_abs_diff
              << ", bit_diff=" << r4.bit_mismatches << "\n";

    if (r2.tol_mismatches || r3.tol_mismatches || r4.tol_mismatches) {
        throw std::runtime_error("Ошибка проверки прямоугольных некратных матриц!");
    }
}

} // namespace

int main(int argc, char** argv) {
    try {
#ifndef NDEBUG
        std::cerr << "[ПРЕДУПРЕЖДЕНИЕ] Программа собрана без -DNDEBUG (Debug запрещён).\n";
#endif
#if defined(__APPLE__)
        pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE, 0);
#endif
        std::size_t runs = 3;
        std::string csv_path;
        std::vector<std::size_t> extra_sizes;
        bool do_rect = true;
        bool skip_naive = false;

        for (int i = 1; i < argc; ++i) {
            const std::string arg = argv[i];
            auto next_val = [&]() -> std::string {
                if (i + 1 >= argc) {
                    throw std::runtime_error("Отсутствует значение для параметра " + arg);
                }
                return argv[++i];
            };
            if (arg == "--help" || arg == "-h") {
                print_usage(argv[0]);
                return 0;
            } else if (arg == "--runs") {
                std::size_t pos = 0;
                const std::string v = next_val();
                runs = static_cast<std::size_t>(std::stoull(v, &pos, 10));
                if (pos != v.size() || runs == 0) {
                    throw std::runtime_error("Некорректное значение --runs: " + v);
                }
            } else if (arg == "--sizes") {
                extra_sizes = parse_sizes(next_val());
            } else if (arg == "--csv") {
                csv_path = next_val();
            } else if (arg == "--verify-rect") {
                do_rect = true;
            } else if (arg == "--skip-naive") {
                skip_naive = true;
            } else {
                throw std::runtime_error("Неизвестный параметр: " + arg);
            }
        }

        std::cout << "=== Лабораторная работа №2: Векторизация перемножения матриц ===\n"
                  << "Процессор      : " << query_cpu_brand() << "\n"
                  << "Тип данных     : float (" << sizeof(lab2::Scalar) << " байта, вариант гр. 250541 №4)\n"
                  << "SIMD-бэкенд    : " << lab2::active_simd_backend() << "\n"
                  << "Режим FMA      : "
#if defined(LAB2_USE_FMA)
                  << "включён (std::fmaf / аппаратный FMA, строгий порядок по k)\n"
#else
                  << "отключён (-ffp-contract=off, раздельные mul + add)\n"
#endif
                  << "Выравнивание   : " << lab2::kMatrixAlign << " байт\n"
                  << "Фиксированный N: " << lab2::kFixedN << " x " << lab2::kFixedN << "\n"
                  << "Транспонирование: не применяется (запрещено заданием)\n"
                  << "=================================================================\n";

        struct StoredRun {
            std::size_t n;
            bool fixed;
            std::vector<MethodRow> rows;
        };
        std::vector<StoredRun> all_results;

        if (extra_sizes.empty()) {
            all_results.push_back({lab2::kFixedN, true, benchmark_square(lab2::kFixedN, true, runs, skip_naive)});
        } else {
            for (const std::size_t sz : extra_sizes) {
                const bool is_fixed = (sz == lab2::kFixedN);
                all_results.push_back({sz, is_fixed, benchmark_square(sz, is_fixed, runs, skip_naive)});
            }
        }

        if (do_rect) {
            verify_rectangular_case();
        }

        if (!csv_path.empty()) {
            const auto parent = std::filesystem::path(csv_path).parent_path();
            if (!parent.empty()) {
                std::filesystem::create_directories(parent);
            }
            std::ofstream out(csv_path);
            if (!out) {
                throw std::runtime_error("Не удалось открыть CSV для записи: " + csv_path);
            }
            out << "N,mode,method_id,method_title,median_s,min_s,mean_s,gflops,"
                   "speedup_vs_naive,speedup_vs_scalar,max_abs_diff,max_rel_diff,bit_mismatches,median_ticks\n";
            out << std::fixed << std::setprecision(6);
            for (const auto& sr : all_results) {
                for (const auto& r : sr.rows) {
                    out << sr.n << ','
                        << (sr.fixed ? "fixed" : "dynamic") << ','
                        << r.id << ','
                        << '"' << r.title << '"' << ','
                        << r.median_s << ','
                        << r.min_s << ','
                        << r.mean_s << ','
                        << r.gflops << ','
                        << r.speedup_vs_naive << ','
                        << r.speedup_vs_scalar << ','
                        << std::scientific << r.cmp.max_abs_diff << ','
                        << r.cmp.max_rel_diff << ','
                        << std::fixed << r.cmp.bit_mismatches << ','
                        << r.median_ticks << '\n';
                }
            }
            std::cout << "\nCSV сохранён: " << csv_path << "\n";
        }

        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "Ошибка: " << ex.what() << "\n";
        return 1;
    }
}
