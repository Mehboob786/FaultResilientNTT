#include <stdio.h>
#include <string.h>

#include "../ntt.h"
#include "test_vectors.h"

static int check_equal(const int16_t *a, const int16_t *b) {
    for (int i = 0; i < TV_N; ++i) {
        if (a[i] != b[i]) {
            return 0;
        }
    }
    return 1;
}

int main(void) {
    int failures = 0;

    for (int t = 0; t < TV_COUNT; ++t) {
        const tv_t *vec = tv_all[t];

        int16_t buf[TV_N];
        memcpy(buf, vec->input, sizeof(buf));
        ntt_forward(buf);
        if (!check_equal(buf, vec->forward)) {
            printf("FAIL forward: %s\n", vec->name);
            failures++;
        }

        memcpy(buf, vec->forward, sizeof(buf));
        ntt_inverse(buf);
        if (!check_equal(buf, vec->inverse)) {
            printf("FAIL inverse: %s\n", vec->name);
            failures++;
        }
    }

    if (failures == 0) {
        printf("C NTT tests: PASS (%d vectors)\n", TV_COUNT);
        return 0;
    }

    printf("C NTT tests: FAIL (%d)\n", failures);
    return 1;
}
