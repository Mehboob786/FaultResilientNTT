CC ?= cc
CFLAGS ?= -O3 -std=c99 -Wall -Wextra -Werror

BIN_DIR := bin

all: $(BIN_DIR)/test_c_ntt $(BIN_DIR)/bench_ntt

vectors: tests/test_vectors.json tests/test_vectors.h

tests/test_vectors.json tests/test_vectors.h: scripts/gen_test_vectors.py ntt.py
	PYTHONPATH=. python3 scripts/gen_test_vectors.py

$(BIN_DIR):
	mkdir -p $(BIN_DIR)

$(BIN_DIR)/test_c_ntt: $(BIN_DIR) tests/test_c_ntt.c ntt.c ntt.h tests/test_vectors.h
	$(CC) $(CFLAGS) -o $@ tests/test_c_ntt.c ntt.c

$(BIN_DIR)/bench_ntt: $(BIN_DIR) bench_ntt.c ntt.c ntt.h
	$(CC) $(CFLAGS) -o $@ bench_ntt.c ntt.c

clean:
	rm -rf $(BIN_DIR)

.PHONY: all clean vectors
