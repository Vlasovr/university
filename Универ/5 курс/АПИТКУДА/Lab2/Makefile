SHELL := /bin/bash
CXX := clang++
COMMON := -std=c++17 -O3 -DNDEBUG -ffp-contract=off -Wall -Wextra -Wpedantic
NOVEC  := -fno-vectorize -fno-slp-vectorize
VEC    := -fvectorize -fslp-vectorize -Rpass=loop-vectorize -Rpass-missed=loop-vectorize

TARGET := build/matmul_vec
OBJS   := build/main.o build/matmul_naive.o build/matmul_scalar.o build/matmul_autovec.o build/matmul_simd.o

.PHONY: all run disasm disasm-summary show show-fast plots clean

all: $(TARGET)

build:
	mkdir -p build

results:
	mkdir -p results

build/main.o: src/main.cpp src/matmul.hpp | build
	$(CXX) $(COMMON) -c src/main.cpp -o $@

build/matmul_naive.o: src/matmul_naive.cpp src/matmul.hpp | build
	$(CXX) $(COMMON) $(NOVEC) -c src/matmul_naive.cpp -o $@

build/matmul_scalar.o: src/matmul_scalar.cpp src/matmul.hpp | build
	$(CXX) $(COMMON) $(NOVEC) -c src/matmul_scalar.cpp -o $@

build/matmul_autovec.o: src/matmul_autovec.cpp src/matmul.hpp | build results
	$(CXX) $(COMMON) $(VEC) -c src/matmul_autovec.cpp -o $@ 2> results/rpass_autovec.log
	@cat results/rpass_autovec.log

build/matmul_simd.o: src/matmul_simd.cpp src/matmul.hpp | build
	$(CXX) $(COMMON) -c src/matmul_simd.cpp -o $@

$(TARGET): $(OBJS)
	$(CXX) $(OBJS) -o $@

disasm: $(OBJS) | results
	objdump -d build/matmul_naive.o   > results/disasm_arm64_naive.asm
	objdump -d build/matmul_scalar.o  > results/disasm_arm64_scalar.asm
	objdump -d build/matmul_autovec.o > results/disasm_arm64_autovec.asm
	objdump -d build/matmul_simd.o    > results/disasm_arm64_simd.asm

disasm-summary: disasm
	@printf '\n--- [Lab2] Ключевые циклы в дизассемблере (scalar vs auto-vec vs NEON) ---\n'
	@printf '[1b. Scalar i-k-j: скалярный fmadd s*]\n'
	@grep -m1 -B2 -A2 'fmadd' results/disasm_arm64_scalar.asm
	@printf '\n[2. Auto-vec i-k-j: векторный fmla.4s (1 строка B)]\n'
	@grep -m1 -B2 -A5 'fmla\.4s' results/disasm_arm64_autovec.asm
	@printf '\n[3. Manual NEON: векторный fmla.4s (4 строки B x 4 вектора C)]\n'
	@grep -m1 -B3 -A8 'fmla\.4s' results/disasm_arm64_simd.asm

run: $(TARGET) disasm
	set -o pipefail; ./$(TARGET) all | tee results/run_output.txt

show:
	@$(MAKE) --no-print-directory clean
	@printf '\n--- [Lab2] Сборка и отчёт автовекторизатора (-Rpass=loop-vectorize) ---\n'
	@$(MAKE) --no-print-directory all
	@$(MAKE) --no-print-directory disasm-summary
	@printf '\n--- [Lab2] Полный прогон замеров (512, 1024, 1280, 1536 + 333x277x419) ---\n'
	@$(MAKE) --no-print-directory run

show-fast:
	@$(MAKE) --no-print-directory clean
	@printf '\n--- [Lab2] Сборка и отчёт автовекторизатора (-Rpass=loop-vectorize) ---\n'
	@$(MAKE) --no-print-directory all
	@$(MAKE) --no-print-directory disasm-summary
	@printf '\n--- [Lab2] Быстрый прогон (1536x1536 + 333x277x419, без перезаписи run_output.txt) ---\n'
	./$(TARGET) fixed

plots:
	open results/fig*.png

clean:
	rm -rf build
