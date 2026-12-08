#pragma once

#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

namespace lab1 {

struct ProbeConfig {
    std::string preset_name = "custom";
    std::size_t cache_bytes = 128ull * 1024ull; // Размер исследуемого уровня кэша, байт
    std::size_t offset_mult = 2;                // Множитель m: Offset = m * cache_bytes
    std::size_t stride_bytes = 128;             // Шаг между элементами (размер кэш-линии), байт
    std::size_t n_min = 1;                      // Минимальное число блоков N
    std::size_t n_max = 24;                     // Максимальное число блоков Nmax
    std::size_t iterations = 20'000'000;        // Число переходов t = arr[t] в одном замере
    std::size_t runs = 5;                       // Число повторов для расчёта медианы/среднего
    std::size_t page_align_bytes = 16384;       // Выравнивание буфера по границе страницы
    bool use_efficiency_core = false;           // QoS-подсказка для macOS Apple Silicon
};

struct ProbePoint {
    std::size_t n_ways = 0;            // Тестируемое число фрагментов N
    std::size_t block_bytes = 0;       // cache_bytes / N
    std::size_t lines_per_block = 0;   // Число линий в каждом фрагменте
    std::size_t total_lines = 0;       // Длина замкнутой цепочки (N * lines_per_block)
    std::size_t active_bytes = 0;      // Суммарный объём активных линий (total_lines * stride_bytes)
    double median_ms = 0.0;            // Медианное суммарное время цикла, мс
    double mean_ms = 0.0;              // Среднее суммарное время цикла, мс
    double min_ms = 0.0;               // Минимальное время цикла, мс
    double median_ns_per_hop = 0.0;    // Медианная задержка на 1 обращение, нс
    double mean_ns_per_hop = 0.0;      // Средняя задержка на 1 обращение, нс
    double min_ns_per_hop = 0.0;       // Минимальная задержка на 1 обращение, нс
    double median_ticks_per_hop = 0.0; // Тики аппаратного счётчика на 1 обращение
    double delta_pct = 0.0;            // Прирост задержки относительно N - 1, %
    std::size_t checksum = 0;          // Итоговое значение t (защита от DCE)
};

struct ProbeSummary {
    ProbeConfig config;
    std::size_t offset_bytes = 0;
    std::size_t total_buffer_bytes = 0;
    std::size_t detected_jump_from_n = 0; // Оценка степени ассоциативности (N перед макс. скачком)
    double max_jump_pct = 0.0;
    std::vector<ProbePoint> points;
};

// Проверка корректности параметров перед выделением памяти.
// Возвращает пустую строку при успехе либо описание ошибки.
std::string validate_config(const ProbeConfig& cfg);

// Выполняет серию замеров pointer chasing (t = arr[t]) для N = n_min .. n_max.
// Бросает std::runtime_error при некорректных параметрах или ошибке выделения памяти.
ProbeSummary run_associativity_probe(const ProbeConfig& cfg);

// Запись результатов эксперимента в CSV-файл.
void write_probe_csv(const ProbeSummary& summary, const std::string& path);

} // namespace lab1
