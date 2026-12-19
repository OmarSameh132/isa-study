#include <stdint.h>
int bitcount(uint64_t x) {
    int c = 0;
    while (x) { c += x & 1; x >>= 1; }
    return c;
}
