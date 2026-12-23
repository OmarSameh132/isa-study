/* ifelse_chain: a chain of range checks, each with a different operation.
 * Stresses: compare-and-branch sequences (x86-64 cmp + jcc vs. one RISC-V branch
 * with an immediate loaded into a register first) and division by a constant. */
int ifelse_chain(int x) {
    if (x < 10) return x * 2;
    else if (x < 100) return x + 50;
    else if (x < 1000) return x - 7;
    else if (x < 10000) return x / 3;
    else return x ^ 0x55;
}
