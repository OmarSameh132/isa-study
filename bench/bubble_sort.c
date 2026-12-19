#include <stdint.h>
void bubble_sort(int32_t *a, int64_t n) {
    for (int64_t i = 0; i < n - 1; i++)
        for (int64_t j = 0; j < n - 1 - i; j++)
            if (a[j] > a[j + 1]) { int32_t t = a[j]; a[j] = a[j + 1]; a[j + 1] = t; }
}
