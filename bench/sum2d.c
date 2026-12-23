/* sum2d: sum of a row-major int32 matrix with nested loops.
 * Stresses: 2-D index arithmetic (i * cols + j), sign extension of int32 loads,
 * and loop optimizations across two nesting levels. */
#include <stdint.h>
int64_t sum2d(const int32_t *m, int64_t rows, int64_t cols) {
    int64_t s = 0;
    for (int64_t i = 0; i < rows; i++)
        for (int64_t j = 0; j < cols; j++)
            s += m[i * cols + j];
    return s;
}
