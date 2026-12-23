/* arith_mix: straight-line integer arithmetic, no loops or branches.
 * Stresses: 64-bit multiply, shift/OR mixing, division and remainder by constants,
 * and a 64-bit constant. On x86-64, GCC replaces / 7 and % 13 with multiply-by-
 * reciprocal sequences at -O0 to -O3 and keeps div only at -Os; on RISC-V it keeps
 * divu/remu at every level. The constant is one movabs on x86-64 but a lui/addi/slli
 * sequence on RISC-V. */
#include <stdint.h>
uint64_t arith_mix(uint64_t a, uint64_t b, uint64_t c) {
    uint64_t x = a * b + c;
    x ^= (x << 7) | (x >> 3);
    x = x / 7 + (b % 13);
    return x + 0x123456789ABCDEF0ULL;
}
