/* array_sum: sum of an int64 array.
 * Stresses: a simple counted loop with one load per iteration; the classic
 * candidate for loop unrolling and auto-vectorization at -O3 (SSE2 on x86-64;
 * RISC-V is built without the V extension, so it stays scalar). */
#include <stdint.h>
int64_t array_sum(const int64_t *a, int64_t n) {
    int64_t s = 0;
    for (int64_t i = 0; i < n; i++) s += a[i];
    return s;
}
