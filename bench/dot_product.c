/* dot_product: int32 x int32 products accumulated into an int64.
 * Stresses: a loop with two loads, sign extension and multiply-accumulate.
 * Unlike vec_add and array_sum, it stays scalar at -O3 on x86-64: baseline SSE2
 * has no signed 32x32->64-bit vector multiply. */
#include <stdint.h>
int64_t dot_product(const int32_t *a, const int32_t *b, int64_t n) {
    int64_t s = 0;
    for (int64_t i = 0; i < n; i++) s += (int64_t)a[i] * b[i];
    return s;
}
