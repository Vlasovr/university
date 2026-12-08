#pragma once

#include <cstddef>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <string>
#include <vector>

#if defined(__APPLE__)
#include <pthread/qos.h>
#include <sys/sysctl.h>
#include <sys/types.h>
#elif defined(_WIN32)
#include <intrin.h>
#include <windows.h>
#endif

#if !defined(_WIN32) && (defined(__x86_64__) || defined(__i386__))
#include <cpuid.h>
#endif

namespace lab1 {

struct CacheLevelInfo {
    std::string label;
    std::size_t size_bytes = 0;
    std::size_t line_bytes = 0;
    std::size_t ways = 0; // 0 если ОС/интерфейс не раскрывает ассоциативность
    std::size_t shared_by_cpus = 0;
};

struct SystemCacheInfo {
    std::string cpu_brand = "Unknown CPU";
    std::string arch =
#if defined(__aarch64__) || defined(_M_ARM64)
        "arm64 (AArch64)";
#elif defined(__x86_64__) || defined(_M_X64)
        "x86-64";
#else
        "unknown";
#endif
    std::string os =
#if defined(__APPLE__)
        "macOS";
#elif defined(_WIN32)
        "Windows";
#elif defined(__linux__)
        "Linux";
#else
        "Unix/Other";
#endif
    std::size_t page_size_bytes = 4096;
    std::size_t cache_line_bytes = 64;
    std::size_t ram_bytes = 0;
    std::size_t physical_cpus = 0;
    std::size_t logical_cpus = 0;
    std::vector<CacheLevelInfo> caches;
};

inline std::uint64_t read_hw_counter() noexcept {
#if defined(__aarch64__)
    std::uint64_t val = 0;
    asm volatile("mrs %0, cntvct_el0" : "=r"(val));
    return val;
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

inline std::uint64_t read_hw_counter_freq_hz() noexcept {
#if defined(__aarch64__)
    std::uint64_t freq = 0;
    asm volatile("mrs %0, cntfrq_el0" : "=r"(freq));
    return freq;
#else
    return 0;
#endif
}

inline const char* hw_counter_name() noexcept {
#if defined(__aarch64__)
    return "cntvct_el0";
#elif defined(__x86_64__) || defined(_M_X64) || defined(__i386__) || defined(_M_IX86)
    return "rdtsc";
#else
    return "none";
#endif
}

inline bool set_thread_core_preference(bool efficiency_core) noexcept {
#if defined(__APPLE__)
    const qos_class_t qos = efficiency_core ? QOS_CLASS_BACKGROUND : QOS_CLASS_USER_INTERACTIVE;
    return pthread_set_qos_class_self_np(qos, 0) == 0;
#else
    (void)efficiency_core;
    return false;
#endif
}

#if defined(__APPLE__)
inline bool read_sysctl_u64(const char* name, std::size_t& out) {
    std::uint64_t v = 0;
    std::size_t sz = sizeof(v);
    if (sysctlbyname(name, &v, &sz, nullptr, 0) == 0 && sz == sizeof(v)) {
        out = static_cast<std::size_t>(v);
        return true;
    }
    std::uint32_t v32 = 0;
    sz = sizeof(v32);
    if (sysctlbyname(name, &v32, &sz, nullptr, 0) == 0 && sz == sizeof(v32)) {
        out = static_cast<std::size_t>(v32);
        return true;
    }
    return false;
}

inline std::string read_sysctl_string(const char* name) {
    std::size_t sz = 0;
    if (sysctlbyname(name, nullptr, &sz, nullptr, 0) != 0 || sz == 0) {
        return {};
    }
    std::string buf(sz, '\0');
    if (sysctlbyname(name, buf.data(), &sz, nullptr, 0) != 0) {
        return {};
    }
    while (!buf.empty() && buf.back() == '\0') {
        buf.pop_back();
    }
    return buf;
}
#endif

#if defined(__x86_64__) || defined(_M_X64)
inline void cpuid_query(std::uint32_t leaf, std::uint32_t subleaf,
                        std::uint32_t& eax, std::uint32_t& ebx,
                        std::uint32_t& ecx, std::uint32_t& edx) {
#if defined(_MSC_VER)
    int regs[4] = {0, 0, 0, 0};
    __cpuidex(regs, static_cast<int>(leaf), static_cast<int>(subleaf));
    eax = static_cast<std::uint32_t>(regs[0]);
    ebx = static_cast<std::uint32_t>(regs[1]);
    ecx = static_cast<std::uint32_t>(regs[2]);
    edx = static_cast<std::uint32_t>(regs[3]);
#else
    __cpuid_count(leaf, subleaf, eax, ebx, ecx, edx);
#endif
}

inline void append_x86_cpuid_caches(SystemCacheInfo& info) {
    std::uint32_t eax = 0, ebx = 0, ecx = 0, edx = 0;
    cpuid_query(0, 0, eax, ebx, ecx, edx);
    const std::uint32_t max_leaf = eax;

    char vendor[13] = {};
    std::memcpy(vendor + 0, &ebx, sizeof(ebx));
    std::memcpy(vendor + 4, &edx, sizeof(edx));
    std::memcpy(vendor + 8, &ecx, sizeof(ecx));

    if (info.cpu_brand == "Unknown CPU") {
        std::uint32_t ext_max = 0, r1 = 0, r2 = 0, r3 = 0;
        cpuid_query(0x80000000u, 0, ext_max, r1, r2, r3);
        if (ext_max >= 0x80000004u) {
            char brand[49] = {};
            for (std::uint32_t i = 0; i < 3; ++i) {
                std::uint32_t a = 0, b = 0, c = 0, d = 0;
                cpuid_query(0x80000002u + i, 0, a, b, c, d);
                std::memcpy(brand + i * 16 + 0, &a, 4);
                std::memcpy(brand + i * 16 + 4, &b, 4);
                std::memcpy(brand + i * 16 + 8, &c, 4);
                std::memcpy(brand + i * 16 + 12, &d, 4);
            }
            info.cpu_brand = brand;
        }
    }

    std::uint32_t target_leaf = 0x04;
    if (std::string(vendor) == "AuthenticAMD") {
        cpuid_query(0x80000000u, 0, eax, ebx, ecx, edx);
        if (eax >= 0x8000001Du) {
            target_leaf = 0x8000001Du;
        }
    } else if (max_leaf < 0x04) {
        return;
    }

    for (std::uint32_t sub = 0; sub < 16; ++sub) {
        cpuid_query(target_leaf, sub, eax, ebx, ecx, edx);
        const std::uint32_t cache_type = eax & 0x1Fu;
        if (cache_type == 0) {
            break;
        }
        const std::uint32_t level = (eax >> 5) & 0x7u;
        const std::size_t line = (ebx & 0xFFFu) + 1u;
        const std::size_t partitions = ((ebx >> 12) & 0x3FFu) + 1u;
        const std::size_t ways = ((ebx >> 22) & 0x3FFu) + 1u;
        const std::size_t sets = static_cast<std::size_t>(ecx) + 1u;
        const std::size_t shared = ((eax >> 14) & 0xFFFu) + 1u;
        const std::size_t total = line * partitions * ways * sets;

        std::string kind = (cache_type == 1) ? "D" : (cache_type == 2) ? "I" : "U";
        info.caches.push_back(CacheLevelInfo{
            "L" + std::to_string(level) + kind + " (CPUID)",
            total,
            line,
            ways,
            shared,
        });
        if (line > 0) {
            info.cache_line_bytes = line;
        }
    }
}
#endif

inline SystemCacheInfo query_system_cache_info() {
    SystemCacheInfo info;

#if defined(__APPLE__)
    const std::string brand = read_sysctl_string("machdep.cpu.brand_string");
    if (!brand.empty()) {
        info.cpu_brand = brand;
    }
    read_sysctl_u64("hw.pagesize", info.page_size_bytes);
    read_sysctl_u64("hw.cachelinesize", info.cache_line_bytes);
    read_sysctl_u64("hw.memsize", info.ram_bytes);
    read_sysctl_u64("hw.physicalcpu", info.physical_cpus);
    read_sysctl_u64("hw.logicalcpu", info.logical_cpus);

    std::size_t p_l1i = 0, p_l1d = 0, p_l2 = 0, p_cpus_l2 = 1;
    if (read_sysctl_u64("hw.perflevel0.l1dcachesize", p_l1d)) {
        const std::string p_name = read_sysctl_string("hw.perflevel0.name");
        const std::string tag = p_name.empty() ? "P-core" : p_name;
        if (read_sysctl_u64("hw.perflevel0.l1icachesize", p_l1i)) {
            info.caches.push_back({"L1I (" + tag + ")", p_l1i, info.cache_line_bytes, 0, 1});
        }
        info.caches.push_back({"L1D (" + tag + ")", p_l1d, info.cache_line_bytes, 0, 1});
        if (read_sysctl_u64("hw.perflevel0.l2cachesize", p_l2)) {
            read_sysctl_u64("hw.perflevel0.cpusperl2", p_cpus_l2);
            info.caches.push_back({"L2 (" + tag + ")", p_l2, info.cache_line_bytes, 0, p_cpus_l2});
        }
    }

    std::size_t e_l1i = 0, e_l1d = 0, e_l2 = 0, e_cpus_l2 = 1;
    if (read_sysctl_u64("hw.perflevel1.l1dcachesize", e_l1d)) {
        const std::string e_name = read_sysctl_string("hw.perflevel1.name");
        const std::string tag = e_name.empty() ? "E-core" : e_name;
        if (read_sysctl_u64("hw.perflevel1.l1icachesize", e_l1i)) {
            info.caches.push_back({"L1I (" + tag + ")", e_l1i, info.cache_line_bytes, 0, 1});
        }
        info.caches.push_back({"L1D (" + tag + ")", e_l1d, info.cache_line_bytes, 0, 1});
        if (read_sysctl_u64("hw.perflevel1.l2cachesize", e_l2)) {
            read_sysctl_u64("hw.perflevel1.cpusperl2", e_cpus_l2);
            info.caches.push_back({"L2 (" + tag + ")", e_l2, info.cache_line_bytes, 0, e_cpus_l2});
        }
    }

    std::size_t l3 = 0;
    if (read_sysctl_u64("hw.l3cachesize", l3) && l3 > 0) {
        info.caches.push_back({"L3", l3, info.cache_line_bytes, 0, info.physical_cpus});
    }
#endif

#if defined(__x86_64__) || defined(_M_X64)
    if (info.caches.empty()) {
        append_x86_cpuid_caches(info);
    }
#endif

    return info;
}

inline std::string format_bytes(std::size_t bytes) {
    constexpr std::size_t kGiB = 1024ull * 1024ull * 1024ull;
    constexpr std::size_t kMiB = 1024ull * 1024ull;
    constexpr std::size_t kKiB = 1024ull;
    if (bytes >= kGiB && bytes % kGiB == 0) {
        return std::to_string(bytes / kGiB) + " GiB";
    }
    if (bytes >= kMiB && bytes % kMiB == 0) {
        return std::to_string(bytes / kMiB) + " MiB";
    }
    if (bytes >= kKiB && bytes % kKiB == 0) {
        return std::to_string(bytes / kKiB) + " KiB";
    }
    return std::to_string(bytes) + " B";
}

inline void print_system_info(const SystemCacheInfo& info, std::ostream& os) {
    os << "=== Информация о процессоре и кэш-памяти ===\n";
    os << "Процессор       : " << info.cpu_brand << "\n";
    os << "Архитектура / ОС: " << info.arch << " / " << info.os << "\n";
    os << "Ядра (физ/лог)  : " << info.physical_cpus << " / " << info.logical_cpus << "\n";
    os << "ОЗУ             : " << format_bytes(info.ram_bytes) << "\n";
    os << "Размер страницы : " << format_bytes(info.page_size_bytes) << "\n";
    os << "Кэш-линия       : " << info.cache_line_bytes << " B\n";
    os << "Аппарат. счётчик: " << hw_counter_name();
    if (const auto f = read_hw_counter_freq_hz(); f > 0) {
        os << " (" << (f / 1000000.0) << " MHz)";
    }
    os << "\n";
    for (const auto& c : info.caches) {
        os << "  - " << c.label << ": " << format_bytes(c.size_bytes)
           << ", линия " << c.line_bytes << " B";
        if (c.ways > 0) {
            os << ", ассоциативность " << c.ways << "-way";
        } else {
            os << ", ассоциативность не раскрывается ОС";
        }
        if (c.shared_by_cpus > 1) {
            const std::size_t mod100 = c.shared_by_cpus % 100;
            const std::size_t mod10 = c.shared_by_cpus % 10;
            const char* word = (mod100 >= 11 && mod100 <= 14) ? "ядер"
                             : (mod10 == 1) ? "ядро"
                             : (mod10 >= 2 && mod10 <= 4) ? "ядра"
                             : "ядер";
            os << ", общий на " << c.shared_by_cpus << " " << word;
        }
        os << "\n";
    }
    os << "============================================\n";
}

} // namespace lab1
