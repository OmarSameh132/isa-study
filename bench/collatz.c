/* collatz: number of Collatz steps until n reaches 1.
 * Stresses: a data-dependent while loop with an if/else on the low bit:
 * multiply-add, shift and an exit test against a constant in every iteration. */
#include <stdint.h>
uint64_t collatz(uint64_t n) {
    uint64_t steps = 0;
    while (n != 1) {
        if (n & 1) n = 3 * n + 1; else n >>= 1;
        steps++;
    }
    return steps;
}
