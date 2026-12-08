#include "cache_probe.hpp"
#include "sys_info.hpp"

#include <algorithm>
#include <chrono>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <limits>
#include <memory>
#include <numeric>
#include <stdexcept>

#if defined(_WIN32)
#include <malloc.h>
#endif

namespace lab1 {
namespace {

struct AlignedDeleter {
    void operator()(std::size_t* ptr) const noexcept {
        if (!ptr) {
            return;
        }
#if defined(_WIN32)
        _aligned_free(ptr);
#else
        std::free(ptr);
#endif
    }
};

using AlignedIndexBuffer = std::unique_ptr<std::size_t[], AlignedDeleter>;

AlignedIndexBuffer allocate_aligned_indices(std::size_t count, std::size_t alignment) {
    if (count > std::numeric_limits<std::size_t>::max() / sizeof(std::size_t)) {
        throw std::runtime_error("Переполнение при вычислении размера буфера.");
    }
    const std::size_t bytes = count * sizeof(std::size_t);
    const std::size_t eff_align = std::max(alignment, alignof(std::size_t));

    void* raw = nullptr;
#if defined(_WIN32)
    raw = _aligned_malloc(bytes, eff_align);
    if (!raw) {
        throw std::runtime_error("Не удалось выделить выровненную память (" +
                                 format_bytes(bytes) + ").");
    }
#else
    if (posix_memalign(&raw, eff_align, bytes) != 0 || !raw) {
        throw std::runtime_error("Не удалось выделить выровненную память (" +
                                 format_bytes(bytes) + ").");
    }
#endif
    return AlignedIndexBuffer(static_cast<std::size_t*>(raw));
}

// Инициализация единого замкнутого цикла индексов по схеме pointer chasing:
// (b, j) -> (b + 1, j) для b = 0..N-2,
// (N - 1, j) -> (0, j + 1) для j = 0..lines_per_block-2,
// (N - 1, lines_per_block - 1) -> (0, 0).
void init_pointer_chain(std::size_t* arr,
                        std::size_t n_blocks,
                        std::size_t lines_per_block,
                        std::size_t offset_elems,
                        std::size_t stride_elems) {
    for (std::size_t j = 0; j < lines_per_block; ++j) {
        const std::size_t line_off = j * stride_elems;
        for (std::size_t b = 0; b + 1 < n_blocks; ++b) {
            arr[b * offset_elems + line_off] = (b + 1) * offset_elems + line_off;
        }
        const std::size_t next_line_off = ((j + 1) % lines_per_block) * stride_elems;
        arr[(n_blocks - 1) * offset_elems + line_off] = next_line_off;
    }
}

double compute_median(std::vector<double> values) {
    std::sort(values.begin(), values.end());
    const std::size_t n = values.size();
    if (n % 2 == 1) {
        return values[n / 2];
    }
    return 0.5 * (values[n / 2 - 1] + values[n / 2]);
}

// Запрет встраивания исключает переупорядочивание с таймером и облегчает инспекцию в objdump.
#if defined(__GNUC__) || defined(__clang__)
__attribute__((noinline))
#elif defined(_MSC_VER)
__declspec(noinline)
#endif
std::size_t traverse_chain(const std::size_t* arr, std::size_t iterations) noexcept {
    std::size_t t = 0;
    for (std::size_t k = 0; k < iterations; ++k) {
        t = arr[t];
    }
    return t;
}

volatile std::size_t g_sink = 0;

} // namespace

std::string validate_config(const ProbeConfig& cfg) {
    if (cfg.cache_bytes == 0) {
        return "Размер кэша (--cache) должен быть больше 0.";
    }
    if (cfg.offset_mult == 0) {
        return "Множитель смещения (--offset-mult) должен быть больше 0.";
    }
    if (cfg.stride_bytes < sizeof(std::size_t) || (cfg.stride_bytes % sizeof(std::size_t)) != 0) {
        return "Шаг (--stride) должен быть кратен sizeof(size_t) (" +
               std::to_string(sizeof(std::size_t)) + " байт).";
    }
    if (cfg.n_min == 0 || cfg.n_max < cfg.n_min) {
        return "Некорректный диапазон N: требуется 1 <= n_min <= n_max.";
    }
    if (cfg.iterations == 0) {
        return "Число итераций (--iters) должно быть больше 0.";
    }
    if (cfg.runs == 0) {
        return "Число повторов (--runs) должно быть больше 0.";
    }
    if ((cfg.cache_bytes / cfg.n_max) < cfg.stride_bytes) {
        return "При Nmax=" + std::to_string(cfg.n_max) +
               " размер блока (cache / Nmax) меньше шага stride (" +
               std::to_string(cfg.stride_bytes) + " Б).";
    }
    if (cfg.cache_bytes > std::numeric_limits<std::size_t>::max() / cfg.offset_mult) {
        return "Переполнение при вычислении offset_bytes.";
    }
    const std::size_t offset_bytes = cfg.cache_bytes * cfg.offset_mult;
    if (offset_bytes % sizeof(std::size_t) != 0) {
        return "Offset должен быть кратен sizeof(size_t).";
    }
    if (offset_bytes > std::numeric_limits<std::size_t>::max() / cfg.n_max) {
        return "Переполнение при вычислении общего размера массива.";
    }
    return {};
}

ProbeSummary run_associativity_probe(const ProbeConfig& cfg) {
    if (const std::string err = validate_config(cfg); !err.empty()) {
        throw std::runtime_error(err);
    }

    set_thread_core_preference(cfg.use_efficiency_core);

    const std::size_t offset_bytes = cfg.cache_bytes * cfg.offset_mult;
    const std::size_t offset_elems = offset_bytes / sizeof(std::size_t);
    const std::size_t stride_elems = cfg.stride_bytes / sizeof(std::size_t);
    const std::size_t total_elems = cfg.n_max * offset_elems;
    const std::size_t total_bytes = total_elems * sizeof(std::size_t);

    AlignedIndexBuffer arr = allocate_aligned_indices(total_elems, cfg.page_align_bytes);

    // Предварительное касание страниц (page fault вне измерительной секции).
    const std::size_t page_step = std::max<std::size_t>(1, cfg.page_align_bytes / sizeof(std::size_t));
    for (std::size_t idx = 0; idx < total_elems; idx += page_step) {
        arr[idx] = 0;
    }

    ProbeSummary summary;
    summary.config = cfg;
    summary.offset_bytes = offset_bytes;
    summary.total_buffer_bytes = total_bytes;
    summary.points.reserve(cfg.n_max - cfg.n_min + 1);

    using Clock = std::chrono::high_resolution_clock;

    for (std::size_t n = cfg.n_min; n <= cfg.n_max; ++n) {
        const std::size_t block_bytes = cfg.cache_bytes / n;
        const std::size_t lines_per_block = block_bytes / cfg.stride_bytes;
        const std::size_t cycle_len = n * lines_per_block;

        init_pointer_chain(arr.get(), n, lines_per_block, offset_elems, stride_elems);

        // Прогрев: 2 полных обхода цепочки (исключаем холодные промахи).
        const std::size_t warmup_iters = std::max<std::size_t>(cycle_len * 2, 10'000);
        g_sink = traverse_chain(arr.get(), warmup_iters);

        std::vector<double> run_ms;
        std::vector<double> run_ticks;
        run_ms.reserve(cfg.runs);
        run_ticks.reserve(cfg.runs);

        std::size_t last_t = 0;
        for (std::size_t r = 0; r < cfg.runs; ++r) {
            const auto t0 = Clock::now();
            const std::uint64_t c0 = read_hw_counter();
            last_t = traverse_chain(arr.get(), cfg.iterations);
            const std::uint64_t c1 = read_hw_counter();
            const auto t1 = Clock::now();

            g_sink = last_t;
            const double elapsed_ms =
                std::chrono::duration<double, std::milli>(t1 - t0).count();
            run_ms.push_back(elapsed_ms);
            run_ticks.push_back(
                static_cast<double>(c1 - c0) / static_cast<double>(cfg.iterations));
        }

        const double med_ms = compute_median(run_ms);
        const double mean_ms =
            std::accumulate(run_ms.begin(), run_ms.end(), 0.0) / static_cast<double>(run_ms.size());
        const double min_ms = *std::min_element(run_ms.begin(), run_ms.end());
        const double med_ticks = compute_median(run_ticks);

        const double iters_d = static_cast<double>(cfg.iterations);
        ProbePoint pt;
        pt.n_ways = n;
        pt.block_bytes = block_bytes;
        pt.lines_per_block = lines_per_block;
        pt.total_lines = cycle_len;
        pt.active_bytes = cycle_len * cfg.stride_bytes;
        pt.median_ms = med_ms;
        pt.mean_ms = mean_ms;
        pt.min_ms = min_ms;
        pt.median_ns_per_hop = (med_ms * 1.0e6) / iters_d;
        pt.mean_ns_per_hop = (mean_ms * 1.0e6) / iters_d;
        pt.min_ns_per_hop = (min_ms * 1.0e6) / iters_d;
        pt.median_ticks_per_hop = med_ticks;
        pt.checksum = last_t;

        if (!summary.points.empty()) {
            const double prev_ns = summary.points.back().median_ns_per_hop;
            if (prev_ns > 0.0) {
                pt.delta_pct = ((pt.median_ns_per_hop - prev_ns) / prev_ns) * 100.0;
                if (pt.n_ways >= 2 && pt.delta_pct > summary.max_jump_pct) {
                    summary.max_jump_pct = pt.delta_pct;
                    summary.detected_jump_from_n = pt.n_ways - 1;
                }
            }
        }
        summary.points.push_back(pt);
    }

    return summary;
}

void write_probe_csv(const ProbeSummary& summary, const std::string& path) {
    std::ofstream out(path);
    if (!out) {
        throw std::runtime_error("Не удалось открыть CSV-файл для записи: " + path);
    }
    out << "preset,cache_bytes,offset_bytes,stride_bytes,iterations,runs,"
           "N,block_bytes,lines_per_block,total_lines,active_bytes,"
           "median_ms,mean_ms,min_ms,median_ns_per_hop,mean_ns_per_hop,"
           "min_ns_per_hop,median_ticks_per_hop,delta_pct,checksum\n";
    out << std::fixed << std::setprecision(6);
    for (const auto& pt : summary.points) {
        out << summary.config.preset_name << ','
            << summary.config.cache_bytes << ','
            << summary.offset_bytes << ','
            << summary.config.stride_bytes << ','
            << summary.config.iterations << ','
            << summary.config.runs << ','
            << pt.n_ways << ','
            << pt.block_bytes << ','
            << pt.lines_per_block << ','
            << pt.total_lines << ','
            << pt.active_bytes << ','
            << pt.median_ms << ','
            << pt.mean_ms << ','
            << pt.min_ms << ','
            << pt.median_ns_per_hop << ','
            << pt.mean_ns_per_hop << ','
            << pt.min_ns_per_hop << ','
            << pt.median_ticks_per_hop << ','
            << pt.delta_pct << ','
            << pt.checksum << '\n';
    }
}

} // namespace lab1
