#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <time.h>

#include "ntt.h"

static uint32_t lcg_state = 123456789;

static uint16_t lcg_rand(void) {
    lcg_state = 1103515245u * lcg_state + 12345u;
    return (uint16_t)(lcg_state >> 16);
}

static void fill_poly(int16_t r[KYBER_N]) {
    for (unsigned int i = 0; i < KYBER_N; ++i) {
        r[i] = (int16_t)(lcg_rand() % KYBER_Q);
    }
}

static double now_sec(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + (double)ts.tv_nsec / 1e9;
}

int main(int argc, char **argv) {
    int iterations = 10000;
    if (argc > 1) {
        iterations = atoi(argv[1]);
        if (iterations <= 0) iterations = 10000;
    }

    int16_t poly[KYBER_N];
    int16_t out[KYBER_N];

    double t0, t1;

    t0 = now_sec();
    for (int i = 0; i < iterations; ++i) {
        fill_poly(poly);
        ntt_forward(poly);
    }
    t1 = now_sec();
    double baseline = (t1 - t0) / iterations;

    t0 = now_sec();
    for (int i = 0; i < iterations; ++i) {
        fill_poly(poly);
        detect_fault(poly, ntt_forward, out);
    }
    t1 = now_sec();
    double detected = (t1 - t0) / iterations;

    printf("impl,mode,iterations,seconds_per_call\n");
    printf("c,baseline,%d,%.9f\n", iterations, baseline);
    printf("c,checksum_recompute,%d,%.9f\n", iterations, detected);
    return 0;
}
