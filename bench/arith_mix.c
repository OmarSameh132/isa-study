#include <stdint.h>
uint64_t arith_mix(uint64_t a, uint64_t b, uint64_t c) {
    uint64_t x = a * b + c;
    x ^= (x << 7) | (x >> 3);
    x = x / 7 + (b % 13);
    return x + 0x123456789ABCDEF0ULL;
}
