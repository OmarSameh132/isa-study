/* fib: naive recursive Fibonacci.
 * Stresses: recursion. At -O2/-O3 GCC partially inlines the recursion into itself,
 * so this kernel becomes by far the largest (about 300 instructions); the paper
 * therefore also reports totals and geometric means without fib. */
long fib(long n) { return n < 2 ? n : fib(n - 1) + fib(n - 2); }
