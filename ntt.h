#ifndef KYBER_NTT_H
#define KYBER_NTT_H

#include <stdint.h>

#define KYBER_Q 3329
#define KYBER_N 256

#ifdef __cplusplus
extern "C" {
#endif

typedef void (*ntt_fn)(int16_t r[KYBER_N]);

void ntt_forward(int16_t r[KYBER_N]);
void ntt_inverse(int16_t r[KYBER_N]);

uint16_t checksum_ntt(const int16_t r[KYBER_N]);
int detect_fault(const int16_t poly[KYBER_N], ntt_fn fn, int16_t out[KYBER_N]);

#ifdef __cplusplus
}
#endif

#endif
