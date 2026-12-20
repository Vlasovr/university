SHELL := /bin/bash
CXX := clang++
CXXFLAGS := -std=c++17 -O3 -DNDEBUG -Wall -Wextra -Wpedantic
TARGET := build/cache_assoc

.PHONY: all run disasm show show-fast plots clean

all: $(TARGET)

$(TARGET): src/main.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) src/main.cpp -o $(TARGET)

run: $(TARGET)
	mkdir -p results
	set -o pipefail; ./$(TARGET) all | tee results/run_output.txt

disasm: $(TARGET)
	mkdir -p results
	set -o pipefail; objdump -d $(TARGET) | awk '/^[0-9a-f]+ <.*traverse_chain/{f=1} f{print} f && /\tret/{exit}' > results/traverse_chain_arm64.asm
	cat results/traverse_chain_arm64.asm

show:
	@$(MAKE) --no-print-directory clean
	@$(MAKE) --no-print-directory all
	@printf '\n--- [Lab1] Дизассемблер цикла traverse_chain (ARM64, -O3) ---\n'
	@$(MAKE) --no-print-directory disasm
	@printf '\n--- [Lab1] Полный прогон замеров (l1p, l1p_64, l1e, l2p) ---\n'
	@$(MAKE) --no-print-directory run

show-fast:
	@$(MAKE) --no-print-directory clean
	@$(MAKE) --no-print-directory all
	@printf '\n--- [Lab1] Дизассемблер цикла traverse_chain (ARM64, -O3) ---\n'
	@$(MAKE) --no-print-directory disasm
	@printf '\n--- [Lab1] Быстрый прогон (только l1p, без перезаписи run_output.txt) ---\n'
	./$(TARGET) l1p

plots:
	open results/fig*.png

clean:
	rm -rf build
