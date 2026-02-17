#include "ntt.h"

#define QINV -3327     // q^-1 mod 2^16
#define MONT -1044     // 2^16 mod q

static const int16_t zetas[128] = {
    -1044, -758, -359, -1517, 1493, 1422, 287, 202,
    -171, 622, 1577, 182, 962, -1202, -1474, 1468,
    573, -1325, 264, 383, -829, 1458, -1602, -130,
    -681, 1017, 732, 608, -1542, 411, -205, -1571,
    1223, 652, -552, 1015, -1293, 1491, -282, -1544,
    516, -8, -320, -666, -1618, -1162, 126, 1469,
    -853, -90, -271, 830, 107, -1421, -247, -951,
    -398, 961, -1508, -725, 448, -1065, 677, -1275,
    -1103, 430, 555, 843, -1251, 871, 1550, 105,
    422, 587, 177, -235, -291, -460, 1574, 1653,
    -246, 778, 1159, -147, -777, 1483, -602, 1119,
    -1590, 644, -872, 349, 418, 329, -156, -75,
    817, 1097, 603, 610, 1322, -1285, -1465, 384,
    -1215, -136, 1218, -1335, -874, 220, -1187, -1659,
    -1185, -1530, -1278, 794, -1510, -854, -870, 478,
    -108, -308, 996, 991, 958, -1460, 1522, 1628,
};

static int16_t montgomery_reduce(int32_t a) {
    int32_t t;
    int16_t u;

    u = (int16_t)a * QINV;
    t = (int32_t)u * KYBER_Q;
    t = a - t;
    t >>= 16;
    return (int16_t)t;
}

static int16_t barrett_reduce(int16_t a) {
    int32_t t;
    const int32_t v = ((1U << 26) + KYBER_Q / 2) / KYBER_Q;

    t = v * a + (1 << 25);
    t >>= 26;
    t *= KYBER_Q;
    return a - (int16_t)t;
}

static int16_t fqmul(int16_t a, int16_t b) {
    return montgomery_reduce((int32_t)a * b);
}

void ntt_forward(int16_t r[KYBER_N]) {
    unsigned int len, start, j, k = 1;
    int16_t t, zeta;

    for (len = 128; len >= 2; len >>= 1) {
        for (start = 0; start < KYBER_N; start = j + len) {
            zeta = zetas[k++];
            for (j = start; j < start + len; ++j) {
                t = fqmul(zeta, r[j + len]);
                r[j + len] = r[j] - t;
                r[j] = r[j] + t;
            }
        }
    }
}

void ntt_inverse(int16_t r[KYBER_N]) {
    unsigned int len, start, j, k = 127;
    int16_t t, zeta;

    for (len = 2; len <= 128; len <<= 1) {
        for (start = 0; start < KYBER_N; start = j + len) {
            zeta = zetas[k--];
            for (j = start; j < start + len; ++j) {
                t = r[j];
                r[j] = barrett_reduce(t + r[j + len]);
                r[j + len] = r[j + len] - t;
                r[j + len] = fqmul(zeta, r[j + len]);
            }
        }
    }

    for (j = 0; j < KYBER_N; ++j) {
        r[j] = fqmul(r[j], 1441); // mont^2 / 128
    }
}

uint16_t checksum_ntt(const int16_t r[KYBER_N]) {
    uint32_t sum = 0;
    for (unsigned int i = 0; i < KYBER_N; ++i) {
        int16_t x = r[i] % KYBER_Q;
        if (x < 0) {
            x += KYBER_Q;
        }
        sum += (uint16_t)x;
    }
    return (uint16_t)(sum % KYBER_Q);
}

int detect_fault(const int16_t poly[KYBER_N], ntt_fn fn, int16_t out[KYBER_N]) {
    int16_t buf1[KYBER_N];
    int16_t buf2[KYBER_N];

    for (unsigned int i = 0; i < KYBER_N; ++i) {
        buf1[i] = poly[i];
        buf2[i] = poly[i];
    }

    fn(buf1);
    uint16_t c1 = checksum_ntt(buf1);

    fn(buf2);
    uint16_t c2 = checksum_ntt(buf2);

    for (unsigned int i = 0; i < KYBER_N; ++i) {
        out[i] = buf1[i];
    }

    return c1 != c2;
}
