CXX := clang++
COMMON := -std=c++17 -O3 -DNDEBUG -ffp-contract=off -Wall -Wextra -Wpedantic
NOVEC  := -fno-vectorize -fno-slp-vectorize
VEC    := -fvectorize -fslp-vectorize -Rpass=loop-vectorize -Rpass-missed=loop-vectorize

TARGET := build/matmul_vec
OBJS   := build/main.o build/matmul_naive.o build/matmul_scalar.o build/matmul_autovec.o build/matmul_simd.o

.PHONY: all run disasm clean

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

run: $(TARGET) disasm
	./$(TARGET) all | tee results/run_output.txt

clean:
	rm -rf build
