long leaf1(long x) { return x * 3 + 1; }
__attribute__((noinline)) long leaf2(long x) { return x * x - 5; }
long call_chain(long x) { return leaf1(x) + leaf2(x + 1); }
