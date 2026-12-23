/* vec_add: element-wise addition of two int32 arrays.
 * restrict on c tells GCC the output does not alias the inputs, so the loop can be
 * auto-vectorized at -O3 without runtime overlap checks (SSE2 on x86-64; RISC-V is
 * built without V and stays scalar). */
#include <stdint.h>
void vec_add(int32_t *restrict c, const int32_t *a, const int32_t *b, int64_t n) {
    for (int64_t i = 0; i < n; i++) c[i] = a[i] + b[i];
}
