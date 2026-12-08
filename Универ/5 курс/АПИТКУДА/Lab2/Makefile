CXX ?= clang++
MAT_N ?= 1536
COMMON_FLAGS := -std=c++17 -O3 -DNDEBUG -DMAT_N=$(MAT_N) -DLAB2_USE_FMA=1 -ffp-contract=off -Wall -Wextra -Wpedantic
NOVEC_FLAGS := -fno-vectorize -fno-slp-vectorize
VEC_FLAGS := -fvectorize -fslp-vectorize
RPASS_FLAGS := -Rpass=loop-vectorize -Rpass-missed=loop-vectorize

BUILD_DIR := build
BUILD_X86 := build/x86_64
TARGET := $(BUILD_DIR)/matmul_vec
TARGET_X86_SSE2 := $(BUILD_X86)/matmul_vec_sse2
TARGET_X86_AVX2 := $(BUILD_X86)/matmul_vec_avx2

OBJS := \
	$(BUILD_DIR)/main.o \
	$(BUILD_DIR)/matmul_naive.o \
	$(BUILD_DIR)/matmul_scalar.o \
	$(BUILD_DIR)/matmul_autovec.o \
	$(BUILD_DIR)/matmul_simd.o

.PHONY: all run disasm x86 clean

all: $(TARGET)

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

$(BUILD_X86):
	mkdir -p $(BUILD_X86)

results:
	mkdir -p results

$(BUILD_DIR)/main.o: src/main.cpp src/matmul.hpp | $(BUILD_DIR)
	$(CXX) $(COMMON_FLAGS) -c src/main.cpp -o $@

$(BUILD_DIR)/matmul_naive.o: src/matmul_naive.cpp src/matmul.hpp | $(BUILD_DIR)
	$(CXX) $(COMMON_FLAGS) $(NOVEC_FLAGS) -c src/matmul_naive.cpp -o $@

$(BUILD_DIR)/matmul_scalar.o: src/matmul_scalar.cpp src/matmul.hpp | $(BUILD_DIR)
	$(CXX) $(COMMON_FLAGS) $(NOVEC_FLAGS) -c src/matmul_scalar.cpp -o $@

$(BUILD_DIR)/matmul_autovec.o: src/matmul_autovec.cpp src/matmul.hpp | $(BUILD_DIR) results
	$(CXX) $(COMMON_FLAGS) $(VEC_FLAGS) $(RPASS_FLAGS) -c src/matmul_autovec.cpp -o $@ 2> results/rpass_autovec.log
	@cat results/rpass_autovec.log

$(BUILD_DIR)/matmul_simd.o: src/matmul_simd.cpp src/matmul.hpp | $(BUILD_DIR)
	$(CXX) $(COMMON_FLAGS) -c src/matmul_simd.cpp -o $@

$(TARGET): $(OBJS)
	$(CXX) $(OBJS) -o $@

# Кросс-сборка x86-64 (SSE2 без FMA и AVX2+FMA) для проверки переносимости и дизассемблера
X86_SSE2_COMMON := -arch x86_64 -std=c++17 -O3 -DNDEBUG -DMAT_N=$(MAT_N) -msse2 -ffp-contract=off -Wall -Wextra -Wpedantic
X86_AVX2_COMMON := -arch x86_64 -std=c++17 -O3 -DNDEBUG -DMAT_N=$(MAT_N) -mavx2 -mfma -DLAB2_USE_FMA=1 -ffp-contract=off -Wall -Wextra -Wpedantic

x86: | $(BUILD_X86) results
	$(CXX) $(X86_SSE2_COMMON) -c src/main.cpp -o $(BUILD_X86)/main_sse2.o
	$(CXX) $(X86_SSE2_COMMON) $(NOVEC_FLAGS) -c src/matmul_naive.cpp -o $(BUILD_X86)/naive_sse2.o
	$(CXX) $(X86_SSE2_COMMON) $(NOVEC_FLAGS) -c src/matmul_scalar.cpp -o $(BUILD_X86)/scalar_sse2.o
	$(CXX) $(X86_SSE2_COMMON) $(VEC_FLAGS) -c src/matmul_autovec.cpp -o $(BUILD_X86)/autovec_sse2.o
	$(CXX) $(X86_SSE2_COMMON) -c src/matmul_simd.cpp -o $(BUILD_X86)/simd_sse2.o
	$(CXX) -arch x86_64 $(BUILD_X86)/*_sse2.o -o $(TARGET_X86_SSE2)
	$(CXX) $(X86_AVX2_COMMON) -c src/main.cpp -o $(BUILD_X86)/main_avx2.o
	$(CXX) $(X86_AVX2_COMMON) $(NOVEC_FLAGS) -c src/matmul_naive.cpp -o $(BUILD_X86)/naive_avx2.o
	$(CXX) $(X86_AVX2_COMMON) $(NOVEC_FLAGS) -c src/matmul_scalar.cpp -o $(BUILD_X86)/scalar_avx2.o
	$(CXX) $(X86_AVX2_COMMON) $(VEC_FLAGS) -c src/matmul_autovec.cpp -o $(BUILD_X86)/autovec_avx2.o
	$(CXX) $(X86_AVX2_COMMON) -c src/matmul_simd.cpp -o $(BUILD_X86)/simd_avx2.o
	$(CXX) -arch x86_64 $(BUILD_X86)/*_avx2.o -o $(TARGET_X86_AVX2)
	objdump -d $(BUILD_X86)/scalar_sse2.o > results/disasm_x86_scalar_sse2.asm
	objdump -d $(BUILD_X86)/autovec_sse2.o > results/disasm_x86_autovec_sse2.asm
	objdump -d $(BUILD_X86)/simd_sse2.o > results/disasm_x86_simd_sse2.asm

disasm: $(OBJS) | results
	objdump -d $(BUILD_DIR)/matmul_naive.o > results/disasm_arm64_naive.asm
	objdump -d $(BUILD_DIR)/matmul_scalar.o > results/disasm_arm64_scalar.asm
	objdump -d $(BUILD_DIR)/matmul_autovec.o > results/disasm_arm64_autovec.asm
	objdump -d $(BUILD_DIR)/matmul_simd.o > results/disasm_arm64_simd.asm

run: $(TARGET) disasm
	./$(TARGET) --runs 3 --sizes 512,1024,1280,1536 --csv results/benchmark_arm64.csv | tee results/run_output.txt

clean:
	rm -rf $(BUILD_DIR)
