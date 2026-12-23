/* bitcount: counts set bits by shifting one bit at a time.
 * Stresses: a data-dependent loop with AND/shift/add and no memory access.
 * No popcnt is used: x86-64 is baseline (no POPCNT) and RISC-V has no Zbb. */
#include <stdint.h>
int bitcount(uint64_t x) {
    int c = 0;
    while (x) { c += x & 1; x >>= 1; }
    return c;
}
