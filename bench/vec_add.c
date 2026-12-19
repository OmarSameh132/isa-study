#include <stdint.h>
void vec_add(int32_t *restrict c, const int32_t *a, const int32_t *b, int64_t n) {
    for (int64_t i = 0; i < n; i++) c[i] = a[i] + b[i];
}
