#include <stdint.h>
int64_t dot_product(const int32_t *a, const int32_t *b, int64_t n) {
    int64_t s = 0;
    for (int64_t i = 0; i < n; i++) s += (int64_t)a[i] * b[i];
    return s;
}
