#include "cache_probe.hpp"
#include "sys_info.hpp"

#include <cstdlib>
#include <filesystem>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

std::size_t parse_size_arg(const std::string& flag, const std::string& value) {
    try {
        std::size_t pos = 0;
        const unsigned long long v = std::stoull(value, &pos, 10);
        if (pos == value.size()) {
            return static_cast<std::size_t>(v);
        }
        const std::string suffix = value.substr(pos);
        if (suffix == "K" || suffix == "k" || suffix == "KB") {
            return static_cast<std::size_t>(v) * 1024ull;
        }
        if (suffix == "M" || suffix == "m" || suffix == "MB") {
            return static_cast<std::size_t>(v) * 1024ull * 1024ull;
        }
        throw std::invalid_argument("unknown suffix");
    } catch (...) {
        throw std::runtime_error("Некорректное числовое значение для " + flag + ": " + value);
    }
}

void print_usage(const char* prog) {
    std::cout
        << "Использование: " << prog << " [опции]\n"
        << "Опции:\n"
        << "  --preset <l1p|l1p_64|l1e|l2p|all>  Готовый набор экспериментов (по умолчанию: l1p)\n"
        << "  --cache <байты|128K|16M>           Размер исследуемого кэша\n"
        << "  --offset-mult <m>                  Множитель смещения Offset = m * cache\n"
        << "  --stride <байты>                   Шаг элемента (обычно размер кэш-линии)\n"
        << "  --nmin <N>                         Начальное N (по умолчанию 1)\n"
        << "  --nmax <N>                         Конечное Nmax (по умолчанию 24)\n"
        << "  --iters <K>                        Число обращений t = arr[t] в замере\n"
        << "  --runs <R>                         Число повторов на каждое N (по умолчанию 5)\n"
        << "  --e-core                           Запросить E-ядро (QoS Background на macOS)\n"
        << "  --csv <путь>                       Сохранить CSV (для --preset all это каталог)\n"
        << "  --help                             Показать справку\n";
}

void print_summary_table(const lab1::ProbeSummary& s) {
    std::cout << "\n--- Эксперимент: " << s.config.preset_name << " ---\n"
              << "Кэш: " << lab1::format_bytes(s.config.cache_bytes)
              << " | Offset: " << lab1::format_bytes(s.offset_bytes)
              << " (m=" << s.config.offset_mult << ")"
              << " | Шаг: " << s.config.stride_bytes << " B"
              << " | Буфер: " << lab1::format_bytes(s.total_buffer_bytes)
              << " | Итераций: " << s.config.iterations
              << " | Повторов: " << s.config.runs
              << " | Профиль ядра: " << (s.config.use_efficiency_core ? "E-core (QoS BG)" : "P-core (QoS UI)")
              << "\n\n";

    std::cout << std::right
              << std::setw(4) << "N"
              << std::setw(12) << "Block, B"
              << std::setw(10) << "Lines/Bl"
              << std::setw(11) << "Active, B"
              << std::setw(12) << "Med, ms"
              << std::setw(12) << "Med, ns/op"
              << std::setw(12) << "Min, ns/op"
              << std::setw(11) << "Delta, %"
              << std::setw(14) << "Checksum"
              << "\n"
              << std::string(98, '-') << "\n";

    for (const auto& pt : s.points) {
        std::cout << std::right
                  << std::setw(4) << pt.n_ways
                  << std::setw(12) << pt.block_bytes
                  << std::setw(10) << pt.lines_per_block
                  << std::setw(11) << pt.active_bytes
                  << std::setw(12) << std::fixed << std::setprecision(3) << pt.median_ms
                  << std::setw(12) << std::fixed << std::setprecision(3) << pt.median_ns_per_hop
                  << std::setw(12) << std::fixed << std::setprecision(3) << pt.min_ns_per_hop
                  << std::setw(11) << std::fixed << std::setprecision(1) << pt.delta_pct
                  << std::setw(14) << pt.checksum
                  << "\n";
    }

    if (s.detected_jump_from_n > 0) {
        std::cout << "\nНаибольший относительный скачок задержки: переход N="
                  << s.detected_jump_from_n << " -> N=" << (s.detected_jump_from_n + 1)
                  << " (+" << std::fixed << std::setprecision(1) << s.max_jump_pct << "%)"
                  << " => оценка степени ассоциативности: " << s.detected_jump_from_n << "-way\n";
    }
}

lab1::ProbeConfig make_preset(const std::string& name, const lab1::SystemCacheInfo& sys) {
    lab1::ProbeConfig cfg;
    cfg.preset_name = name;
    cfg.page_align_bytes = sys.page_size_bytes;
    cfg.runs = 5;

    std::size_t p_l1d = 128ull * 1024ull;
    std::size_t e_l1d = 64ull * 1024ull;
    std::size_t p_l2 = 16ull * 1024ull * 1024ull;
    for (const auto& c : sys.caches) {
        if (c.label.find("L1D (Performance") != std::string::npos || c.label == "L1D (CPUID)") {
            p_l1d = c.size_bytes;
        } else if (c.label.find("L1D (Efficiency") != std::string::npos) {
            e_l1d = c.size_bytes;
        } else if (c.label.find("L2 (Performance") != std::string::npos || c.label == "L2U (CPUID)") {
            p_l2 = c.size_bytes;
        }
    }

    if (name == "l1p") {
        cfg.cache_bytes = p_l1d;
        cfg.offset_mult = 2;
        cfg.stride_bytes = sys.cache_line_bytes;
        cfg.n_min = 1;
        cfg.n_max = 20;
        cfg.iterations = 30'000'000;
        cfg.use_efficiency_core = false;
    } else if (name == "l1p_64") {
        cfg.cache_bytes = p_l1d;
        cfg.offset_mult = 2;
        cfg.stride_bytes = 64;
        cfg.n_min = 1;
        cfg.n_max = 20;
        cfg.iterations = 30'000'000;
        cfg.use_efficiency_core = false;
    } else if (name == "l1e") {
        cfg.cache_bytes = e_l1d;
        cfg.offset_mult = 2;
        cfg.stride_bytes = sys.cache_line_bytes;
        cfg.n_min = 1;
        cfg.n_max = 20;
        cfg.iterations = 20'000'000;
        cfg.use_efficiency_core = true;
    } else if (name == "l2p") {
        cfg.cache_bytes = p_l2;
        cfg.offset_mult = 1;
        cfg.stride_bytes = sys.cache_line_bytes;
        cfg.n_min = 1;
        cfg.n_max = 28;
        cfg.iterations = 8'000'000;
        cfg.use_efficiency_core = false;
    } else {
        throw std::runtime_error("Неизвестный пресет: " + name);
    }
    return cfg;
}

} // namespace

int main(int argc, char** argv) {
    try {
#ifndef NDEBUG
        std::cerr << "[ПРЕДУПРЕЖДЕНИЕ] Программа собрана без -DNDEBUG (возможно Debug). "
                     "По требованиям курса запуск должен выполняться в Release (-O3 -DNDEBUG).\n";
#endif
        const lab1::SystemCacheInfo sys = lab1::query_system_cache_info();
        std::string preset = "l1p";
        std::string csv_path;
        bool custom_override = false;

        lab1::ProbeConfig custom = make_preset("l1p", sys);
        bool has_cache = false, has_mult = false, has_stride = false;
        bool has_nmin = false, has_nmax = false, has_iters = false, has_runs = false;
        bool has_ecore = false;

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
            } else if (arg == "--preset") {
                preset = next_val();
            } else if (arg == "--cache") {
                custom.cache_bytes = parse_size_arg(arg, next_val());
                has_cache = custom_override = true;
            } else if (arg == "--offset-mult") {
                custom.offset_mult = parse_size_arg(arg, next_val());
                has_mult = custom_override = true;
            } else if (arg == "--stride") {
                custom.stride_bytes = parse_size_arg(arg, next_val());
                has_stride = custom_override = true;
            } else if (arg == "--nmin") {
                custom.n_min = parse_size_arg(arg, next_val());
                has_nmin = custom_override = true;
            } else if (arg == "--nmax") {
                custom.n_max = parse_size_arg(arg, next_val());
                has_nmax = custom_override = true;
            } else if (arg == "--iters") {
                custom.iterations = parse_size_arg(arg, next_val());
                has_iters = custom_override = true;
            } else if (arg == "--runs") {
                custom.runs = parse_size_arg(arg, next_val());
                has_runs = custom_override = true;
            } else if (arg == "--e-core") {
                custom.use_efficiency_core = true;
                has_ecore = custom_override = true;
            } else if (arg == "--csv") {
                csv_path = next_val();
            } else {
                throw std::runtime_error("Неизвестный параметр: " + arg);
            }
        }

        lab1::print_system_info(sys, std::cout);

        if (preset == "all") {
            const std::vector<std::string> names = {"l1p", "l1p_64", "l1e", "l2p"};
            if (!csv_path.empty()) {
                std::filesystem::create_directories(csv_path);
            }
            for (const auto& name : names) {
                auto cfg = make_preset(name, sys);
                if (has_runs) cfg.runs = custom.runs;
                const auto summary = lab1::run_associativity_probe(cfg);
                print_summary_table(summary);
                if (!csv_path.empty()) {
                    const auto file = (std::filesystem::path(csv_path) / (name + ".csv")).string();
                    lab1::write_probe_csv(summary, file);
                    std::cout << "CSV сохранён: " << file << "\n";
                }
            }
            return 0;
        }

        auto cfg = make_preset(preset, sys);
        if (custom_override) {
            if (has_cache) cfg.cache_bytes = custom.cache_bytes;
            if (has_mult) cfg.offset_mult = custom.offset_mult;
            if (has_stride) cfg.stride_bytes = custom.stride_bytes;
            if (has_nmin) cfg.n_min = custom.n_min;
            if (has_nmax) cfg.n_max = custom.n_max;
            if (has_iters) cfg.iterations = custom.iterations;
            if (has_runs) cfg.runs = custom.runs;
            if (has_ecore) cfg.use_efficiency_core = custom.use_efficiency_core;
            cfg.preset_name = preset + "_custom";
        }

        const auto summary = lab1::run_associativity_probe(cfg);
        print_summary_table(summary);
        if (!csv_path.empty()) {
            const auto parent = std::filesystem::path(csv_path).parent_path();
            if (!parent.empty()) {
                std::filesystem::create_directories(parent);
            }
            lab1::write_probe_csv(summary, csv_path);
            std::cout << "CSV сохранён: " << csv_path << "\n";
        }
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "Ошибка: " << ex.what() << "\n";
        return 1;
    }
}
