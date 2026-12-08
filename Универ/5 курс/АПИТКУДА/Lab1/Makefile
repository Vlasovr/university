CXX ?= clang++
CXXFLAGS := -std=c++17 -O3 -DNDEBUG -Wall -Wextra -Wpedantic
BUILD_DIR := build
TARGET := $(BUILD_DIR)/cache_assoc
TARGET_X86 := $(BUILD_DIR)/cache_assoc_x86_64
SRCS := src/main.cpp src/cache_probe.cpp

.PHONY: all run x86 clean

all: $(TARGET)

$(TARGET): $(SRCS) src/cache_probe.hpp src/sys_info.hpp | $(BUILD_DIR)
	$(CXX) $(CXXFLAGS) $(SRCS) -o $(TARGET)

x86: $(SRCS) src/cache_probe.hpp src/sys_info.hpp | $(BUILD_DIR)
	$(CXX) -arch x86_64 $(CXXFLAGS) $(SRCS) -o $(TARGET_X86)

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

run: $(TARGET)
	./$(TARGET) --preset all --csv results

clean:
	rm -rf $(BUILD_DIR)
