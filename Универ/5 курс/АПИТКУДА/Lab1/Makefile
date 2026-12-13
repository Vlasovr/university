CXX := clang++
CXXFLAGS := -std=c++17 -O3 -DNDEBUG -Wall -Wextra -Wpedantic
TARGET := build/cache_assoc

.PHONY: all run disasm clean

all: $(TARGET)

$(TARGET): src/main.cpp
	mkdir -p build
	$(CXX) $(CXXFLAGS) src/main.cpp -o $(TARGET)

run: $(TARGET)
	mkdir -p results
	./$(TARGET) all | tee results/run_output.txt

disasm: $(TARGET)
	mkdir -p results
	objdump -d $(TARGET) | awk '/^[0-9a-f]+ <.*traverse_chain/{f=1} f{print} f && /\tret/{exit}' > results/traverse_chain_arm64.asm
	cat results/traverse_chain_arm64.asm

clean:
	rm -rf build
