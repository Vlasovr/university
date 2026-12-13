#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <string>
#include <vector>

#include <pthread/qos.h>
#include <sys/sysctl.h>

static std::size_t read_sysctl_u64(const char* name) {
    std::uint64_t val = 0;
    std::size_t sz = sizeof(val);
    if (sysctlbyname(name, &val, &sz, nullptr, 0) == 0) {
        return static_cast<std::size_t>(val);
    }
    return 0;
}

static std::string read_sysctl_str(const char* name) {
    std::size_t sz = 0;
    if (sysctlbyname(name, nullptr, &sz, nullptr, 0) != 0 || sz == 0) return "Unknown";
    std::string s(sz, '\0');
    sysctlbyname(name, s.data(), &sz, nullptr, 0);
    while (!s.empty() && s.back() == '\0') s.pop_back();
    return s;
}

static std::uint64_t read_cntvct() noexcept {
    std::uint64_t v = 0;
    asm volatile("mrs %0, cntvct_el0" : "=r"(v));
    return v;
}

// Инициализация замкнутого кольца arr[t]:
// внутри столбца j прыгаем через N блоков с шагом Offset (в один и тот же набор кэша),
// из последнего блока переходим в начало следующего столбца j + 1.
static void init_chain(std::size_t* arr, std::size_t n, std::size_t lines,
                       std::size_t offset_elems, std::size_t stride_elems) {
    for (std::size_t j = 0; j < lines; ++j) {
        const std::size_t col = j * stride_elems;
        for (std::size_t b = 0; b + 1 < n; ++b) {
            arr[b * offset_elems + col] = (b + 1) * offset_elems + col;
        }
        const std::size_t next_col = ((j + 1) % lines) * stride_elems;
        arr[(n - 1) * offset_elems + col] = next_col;
    }
}

// Запрет встраивания нужен, чтобы компилятор не смешал цикл с таймером
// и чтобы функцию было легко найти в дизассемблере objdump -d.
__attribute__((noinline))
static std::size_t traverse_chain(const std::size_t* arr, std::size_t iters) noexcept {
    std::size_t t = 0;
    for (std::size_t k = 0; k < iters; ++k) {
        t = arr[t];
    }
    return t;
}

static volatile std::size_t g_sink = 0;

static void run_test(const char* label, std::size_t cache_bytes, std::size_t offset_mult,
                     std::size_t stride_bytes, std::size_t n_max, std::size_t iters,
                     std::size_t runs, bool use_e_core) {
    // На Apple Silicon у P- и E-ядер разный L1D (128 КБ и 64 КБ); направляем поток через QoS.
    pthread_set_qos_class_self_np(
        use_e_core ? QOS_CLASS_BACKGROUND : QOS_CLASS_USER_INTERACTIVE, 0);

    const std::size_t offset_bytes = cache_bytes * offset_mult;
    const std::size_t offset_elems = offset_bytes / sizeof(std::size_t);
    const std::size_t stride_elems = stride_bytes / sizeof(std::size_t);
    const std::size_t total_elems  = n_max * offset_elems;
    const std::size_t total_bytes  = total_elems * sizeof(std::size_t);

    void* raw = nullptr;
    if (posix_memalign(&raw, 16384, total_bytes) != 0 || !raw) {
        std::cerr << "Ошибка выделения памяти (" << total_bytes << " Б)\n";
        std::exit(1);
    }
    auto* arr = static_cast<std::size_t*>(raw);

    // Касаемся каждой 16-КБ страницы заранее, чтобы page faults не попали в замеры.
    const std::size_t page_elems = 16384 / sizeof(std::size_t);
    for (std::size_t idx = 0; idx < total_elems; idx += page_elems) {
        arr[idx] = 0;
    }

    std::cout << "\n=== Тест: " << label
              << " | C=" << (cache_bytes / 1024) << " КБ"
              << " | Offset=" << (offset_bytes / 1024) << " КБ"
              << " | stride=" << stride_bytes << " Б"
              << " | K=" << iters << " | R=" << runs << " ===\n";
    std::cout << std::right
              << std::setw(4)  << "N"
              << std::setw(11) << "Block, B"
              << std::setw(8)  << "Lines"
              << std::setw(11) << "Med, ms"
              << std::setw(11) << "Med, ns"
              << std::setw(11) << "Min, ns"
              << std::setw(10) << "Delta, %"
              << std::setw(12) << "Ticks/op"
              << "\n" << std::string(78, '-') << "\n";

    using Clock = std::chrono::high_resolution_clock;
    double prev_ns = 0.0;
    double max_jump = 0.0;
    std::size_t best_n = 0;

    for (std::size_t n = 1; n <= n_max; ++n) {
        const std::size_t block_bytes = cache_bytes / n;
        const std::size_t lines = block_bytes / stride_bytes;
        init_chain(arr, n, lines, offset_elems, stride_elems);

        // Прогрев кэша перед замером.
        g_sink = traverse_chain(arr, std::max<std::size_t>(2 * n * lines, 10000));

        std::vector<double> ms_runs(runs);
        std::vector<double> tick_runs(runs);
        for (std::size_t r = 0; r < runs; ++r) {
            const auto t0 = Clock::now();
            const std::uint64_t c0 = read_cntvct();
            const std::size_t res = traverse_chain(arr, iters);
            const std::uint64_t c1 = read_cntvct();
            const auto t1 = Clock::now();

            g_sink = res; // защита от удаления цикла оптимизатором -O3
            ms_runs[r]   = std::chrono::duration<double, std::milli>(t1 - t0).count();
            tick_runs[r] = static_cast<double>(c1 - c0) / static_cast<double>(iters);
        }

        std::sort(ms_runs.begin(), ms_runs.end());
        std::sort(tick_runs.begin(), tick_runs.end());
        const double med_ms = ms_runs[runs / 2];
        const double min_ms = ms_runs[0];
        const double med_ns = (med_ms * 1e6) / static_cast<double>(iters);
        const double min_ns = (min_ms * 1e6) / static_cast<double>(iters);
        const double med_tk = tick_runs[runs / 2];

        double delta = 0.0;
        if (n > 1 && prev_ns > 0.0) {
            delta = (med_ns - prev_ns) / prev_ns * 100.0;
            if (delta > max_jump) {
                max_jump = delta;
                best_n = n - 1;
            }
        }
        prev_ns = med_ns;

        std::cout << std::right << std::fixed
                  << std::setw(4)  << n
                  << std::setw(11) << block_bytes
                  << std::setw(8)  << lines
                  << std::setw(11) << std::setprecision(2) << med_ms
                  << std::setw(11) << std::setprecision(3) << med_ns
                  << std::setw(11) << std::setprecision(3) << min_ns
                  << std::setw(10) << std::setprecision(1) << delta
                  << std::setw(12) << std::setprecision(2) << med_tk
                  << "\n";
    }

    std::cout << "Макс. скачок: N=" << best_n << " -> " << (best_n + 1)
              << " (+" << std::fixed << std::setprecision(1) << max_jump
              << "%) => оценка ассоциативности: " << best_n << "-way\n";

    std::free(arr);
}

int main(int argc, char** argv) {
    const std::size_t l1d_p = read_sysctl_u64("hw.perflevel0.l1dcachesize");
    const std::size_t l1d_e = read_sysctl_u64("hw.perflevel1.l1dcachesize");
    const std::size_t l2_p  = read_sysctl_u64("hw.perflevel0.l2cachesize");
    const std::size_t line  = read_sysctl_u64("hw.cachelinesize");
    const std::size_t page  = read_sysctl_u64("hw.pagesize");

    std::cout << "CPU: " << read_sysctl_str("machdep.cpu.brand_string")
              << " | L1D(P)=" << (l1d_p / 1024) << " КБ"
              << " | L1D(E)=" << (l1d_e / 1024) << " КБ"
              << " | L2(P)="  << (l2_p / (1024 * 1024)) << " МБ"
              << " | line="   << line << " Б"
              << " | page="   << (page / 1024) << " КБ\n";

    const std::string mode = (argc > 1) ? argv[1] : "l1p";
    if (mode == "l1p" || mode == "all")
        run_test("l1p",    l1d_p, 2, line, 20, 30'000'000, 5, false);
    if (mode == "l1p_64" || mode == "all")
        run_test("l1p_64", l1d_p, 2, 64,   20, 30'000'000, 5, false);
    if (mode == "l1e" || mode == "all")
        run_test("l1e",    l1d_e, 2, line, 20, 20'000'000, 5, true);
    if (mode == "l2p" || mode == "all")
        run_test("l2p",    l2_p,  1, line, 28,  8'000'000, 5, false);

    return 0;
}
